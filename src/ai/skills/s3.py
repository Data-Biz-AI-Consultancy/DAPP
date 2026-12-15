"""S3SkillsStore — skill packages under ``hermes/{instance}/skills/{name}/``."""

from __future__ import annotations

import io
import zipfile

from src.ai.skills.errors import (
    SkillNotFoundError,
    SkillValidationError,
    SkillsStoreError,
)
from src.ai.skills.frontmatter import parse_skill_frontmatter
from src.ai.skills.protocol import SkillPackage, SkillSummary
from src.ai.skills.validation import (
    MAX_FILE_BYTES,
    SKILL_MD,
    assert_safe_relpath,
    enforce_read_caps,
    validate_skill_files,
    validate_skill_name,
)
from src.utils import lake_s3


class S3SkillsStore:
    """Object-store backend: ``hermes/{instance}/skills/{name}/SKILL.md`` (+ companions)."""

    def __init__(self, prefix: str | None = None) -> None:
        # Live skills live under Hermes (HERMES_INSTANCE_ID, default ``default``).
        raw = prefix if prefix is not None else lake_s3.skills_prefix()
        self.prefix = raw if raw.endswith("/") else f"{raw}/"
        if not lake_s3.lake_configured():
            raise SkillsStoreError(
                "SKILLS_BACKEND=s3 requires LAKE_S3_* to be configured"
            )

    def list(self) -> list[SkillSummary]:
        summaries: list[SkillSummary] = []
        try:
            for name in self._list_skill_names():
                try:
                    body, _ = lake_s3.get_bytes(f"{self.prefix}{name}/{SKILL_MD}")
                except Exception:
                    continue
                try:
                    text = body.decode("utf-8")
                except UnicodeDecodeError:
                    continue
                parsed_name, description = parse_skill_frontmatter(text)
                summaries.append(
                    {
                        "name": parsed_name or name,
                        "description": description,
                    }
                )
        except SkillsStoreError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise SkillsStoreError(f"Cannot list skills: {exc}") from exc
        return summaries

    def get(self, name: str) -> SkillPackage:
        validate_skill_name(name)
        self._require_skill(name)
        files = self._read_files(name)
        description = None
        skill_body = files.get(SKILL_MD)
        if skill_body is not None:
            _, description = parse_skill_frontmatter(skill_body)
        return {"name": name, "description": description, "files": files}

    def put(self, name: str, files: dict[str, str]) -> SkillPackage:
        validate_skill_name(name)
        normalized = validate_skill_files(name, files)
        try:
            self._delete_prefix(f"{self.prefix}{name}/")
            for rel, content in normalized.items():
                key = f"{self.prefix}{name}/{rel}"
                lake_s3.put_bytes(
                    key,
                    content.encode("utf-8"),
                    content_type="text/plain; charset=utf-8",
                )
        except SkillValidationError:
            raise
        except SkillsStoreError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise SkillsStoreError(f"Failed to write skill '{name}': {exc}") from exc
        return self.get(name)

    def delete(self, name: str) -> None:
        validate_skill_name(name)
        self._require_skill(name)
        try:
            self._delete_prefix(f"{self.prefix}{name}/")
        except SkillsStoreError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise SkillsStoreError(f"Failed to delete skill '{name}': {exc}") from exc

    def zip_bytes(self, name: str) -> bytes:
        package = self.get(name)
        buf = io.BytesIO()
        try:
            with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for rel, content in sorted(package["files"].items()):
                    assert_safe_relpath(rel)
                    zf.writestr(f"{name}/{rel}", content.encode("utf-8"))
        except SkillValidationError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise SkillsStoreError(f"Failed to zip skill '{name}': {exc}") from exc
        return buf.getvalue()

    def zip_all_bytes(self) -> bytes:
        """Zip every skill under the prefix. Empty store → valid empty zip."""
        buf = io.BytesIO()
        try:
            with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for name in self._list_skill_names():
                    files = self._read_files(name)
                    for rel, content in sorted(files.items()):
                        assert_safe_relpath(rel)
                        zf.writestr(f"{name}/{rel}", content.encode("utf-8"))
        except SkillValidationError:
            raise
        except SkillsStoreError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise SkillsStoreError(f"Failed to zip all skills: {exc}") from exc
        return buf.getvalue()

    def _require_skill(self, name: str) -> None:
        validate_skill_name(name)
        meta = lake_s3.head_key(f"{self.prefix}{name}/{SKILL_MD}")
        if meta is None:
            raise SkillNotFoundError(f"Skill '{name}' not found")

    def _read_files(self, name: str) -> dict[str, str]:
        files: dict[str, str] = {}
        prefix = f"{self.prefix}{name}/"
        try:
            for key in self._list_all_keys(prefix):
                rel = key[len(prefix) :]
                if not rel or rel.endswith("/"):
                    continue
                assert_safe_relpath(rel)
                data, _ = lake_s3.get_bytes(key)
                if len(data) > MAX_FILE_BYTES:
                    raise SkillValidationError(
                        f"File '{rel}' exceeds {MAX_FILE_BYTES} bytes"
                    )
                files[rel] = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise SkillValidationError("Skill files must be UTF-8 text") from exc
        except (SkillValidationError, SkillsStoreError, SkillNotFoundError):
            raise
        except Exception as exc:  # noqa: BLE001
            raise SkillsStoreError(f"Failed to read skill files: {exc}") from exc
        if SKILL_MD not in files:
            raise SkillNotFoundError(f"Skill '{name}' not found")
        enforce_read_caps(files)
        return files

    def _list_skill_names(self) -> list[str]:
        """Derive skill directory names from keys under the skills prefix."""
        names: set[str] = set()
        for key in self._list_all_keys(self.prefix):
            rel = key[len(self.prefix) :] if key.startswith(self.prefix) else ""
            if not rel or "/" not in rel:
                continue
            name, _, rest = rel.partition("/")
            if name and rest == SKILL_MD:
                names.add(name)
        return sorted(names)

    def _list_all_keys(self, prefix: str) -> list[str]:
        keys: list[str] = []
        token = None
        while True:
            try:
                listed = lake_s3.list_keys(
                    prefix, max_keys=1000, continuation_token=token
                )
            except Exception as exc:  # noqa: BLE001
                raise SkillsStoreError(f"Cannot list prefix '{prefix}': {exc}") from exc
            for obj in listed.get("objects") or []:
                key = obj.get("key")
                if key:
                    keys.append(key)
            if not listed.get("is_truncated"):
                break
            token = listed.get("next_continuation_token")
            if not token:
                break
        return keys

    def _delete_prefix(self, prefix: str) -> None:
        for key in self._list_all_keys(prefix):
            try:
                lake_s3.delete_key(key)
            except Exception as exc:  # noqa: BLE001
                raise SkillsStoreError(f"Failed to delete '{key}': {exc}") from exc

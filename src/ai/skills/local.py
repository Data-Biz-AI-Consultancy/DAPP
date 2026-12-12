"""LocalSkillsStore — Cursor-style skill dirs under SKILLS_ROOT."""

from __future__ import annotations

import io
import re
import shutil
import zipfile
from pathlib import Path

from src.ai.skills.errors import (
    SkillNotFoundError,
    SkillValidationError,
    SkillsStoreError,
)
from src.ai.skills.frontmatter import parse_skill_frontmatter
from src.ai.skills.protocol import SkillPackage, SkillSummary

NAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$|^[a-z0-9]$")
MAX_FILES = 20
MAX_FILE_BYTES = 256 * 1024
MAX_TOTAL_BYTES = 1024 * 1024
SKILL_MD = "SKILL.md"


class LocalSkillsStore:
    """Filesystem backend: ``$root/<name>/SKILL.md`` (+ optional companions)."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root).resolve()
        try:
            self.root.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise SkillsStoreError(f"Cannot create skills root: {exc}") from exc

    def list(self) -> list[SkillSummary]:
        summaries: list[SkillSummary] = []
        try:
            entries = sorted(self.root.iterdir(), key=lambda p: p.name)
        except OSError as exc:
            raise SkillsStoreError(f"Cannot list skills: {exc}") from exc
        for entry in entries:
            if not entry.is_dir() or entry.is_symlink():
                continue
            skill_md = entry / SKILL_MD
            if not skill_md.is_file() or skill_md.is_symlink():
                continue
            try:
                text = skill_md.read_text(encoding="utf-8")
            except OSError:
                continue
            name, description = parse_skill_frontmatter(text)
            summaries.append(
                {
                    "name": name or entry.name,
                    "description": description,
                }
            )
        return summaries

    def get(self, name: str) -> SkillPackage:
        skill_dir = self._require_skill_dir(name)
        files = self._read_files(skill_dir)
        description = None
        skill_body = files.get(SKILL_MD)
        if skill_body is not None:
            _, description = parse_skill_frontmatter(skill_body)
        return {"name": name, "description": description, "files": files}

    def put(self, name: str, files: dict[str, str]) -> SkillPackage:
        self._validate_name(name)
        normalized = self._validate_files(name, files)
        skill_dir = self._skill_dir(name)
        staging = self.root / f".tmp-{name}"
        try:
            if staging.exists():
                shutil.rmtree(staging)
            staging.mkdir(parents=True, exist_ok=False)
            for rel, content in normalized.items():
                dest = staging / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(content, encoding="utf-8")
            if skill_dir.exists():
                shutil.rmtree(skill_dir)
            staging.rename(skill_dir)
        except SkillValidationError:
            raise
        except OSError as exc:
            raise SkillsStoreError(f"Failed to write skill '{name}': {exc}") from exc
        finally:
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)
        return self.get(name)

    def delete(self, name: str) -> None:
        skill_dir = self._require_skill_dir(name)
        try:
            shutil.rmtree(skill_dir)
        except OSError as exc:
            raise SkillsStoreError(f"Failed to delete skill '{name}': {exc}") from exc

    def zip_bytes(self, name: str) -> bytes:
        skill_dir = self._require_skill_dir(name)
        buf = io.BytesIO()
        try:
            with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for path in sorted(skill_dir.rglob("*")):
                    if path.is_symlink():
                        continue
                    if not path.is_file():
                        continue
                    rel = path.relative_to(skill_dir).as_posix()
                    self._assert_safe_relpath(rel)
                    zf.write(path, arcname=f"{name}/{rel}")
        except SkillValidationError:
            raise
        except OSError as exc:
            raise SkillsStoreError(f"Failed to zip skill '{name}': {exc}") from exc
        return buf.getvalue()

    def _skill_dir(self, name: str) -> Path:
        self._validate_name(name)
        return self.root / name

    def _require_skill_dir(self, name: str) -> Path:
        skill_dir = self._skill_dir(name)
        if not skill_dir.is_dir() or skill_dir.is_symlink():
            raise SkillNotFoundError(f"Skill '{name}' not found")
        skill_md = skill_dir / SKILL_MD
        if not skill_md.is_file() or skill_md.is_symlink():
            raise SkillNotFoundError(f"Skill '{name}' not found")
        return skill_dir

    def _read_files(self, skill_dir: Path) -> dict[str, str]:
        files: dict[str, str] = {}
        try:
            for path in sorted(skill_dir.rglob("*")):
                if path.is_symlink():
                    raise SkillValidationError("Symlinks are not allowed in skill packages")
                if not path.is_file():
                    continue
                rel = path.relative_to(skill_dir).as_posix()
                self._assert_safe_relpath(rel)
                data = path.read_bytes()
                if len(data) > MAX_FILE_BYTES:
                    raise SkillValidationError(
                        f"File '{rel}' exceeds {MAX_FILE_BYTES} bytes"
                    )
                files[rel] = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise SkillValidationError("Skill files must be UTF-8 text") from exc
        except SkillValidationError:
            raise
        except OSError as exc:
            raise SkillsStoreError(f"Failed to read skill files: {exc}") from exc
        if len(files) > MAX_FILES:
            raise SkillValidationError(f"Skill has more than {MAX_FILES} files")
        total = sum(len(v.encode("utf-8")) for v in files.values())
        if total > MAX_TOTAL_BYTES:
            raise SkillValidationError(f"Skill exceeds {MAX_TOTAL_BYTES} bytes total")
        return files

    def _validate_name(self, name: str) -> None:
        if not name or not NAME_RE.match(name) or len(name) > 64:
            raise SkillValidationError(
                "Skill name must be lowercase letters, digits, and hyphens "
                "(≤64 chars; cannot start/end with hyphen)"
            )

    def _validate_files(self, name: str, files: dict[str, str]) -> dict[str, str]:
        if not isinstance(files, dict) or not files:
            raise SkillValidationError("files must be a non-empty object")
        if SKILL_MD not in files:
            raise SkillValidationError(f"files must include {SKILL_MD}")
        if len(files) > MAX_FILES:
            raise SkillValidationError(f"At most {MAX_FILES} files allowed")

        normalized: dict[str, str] = {}
        total = 0
        for rel, content in files.items():
            if not isinstance(rel, str) or not isinstance(content, str):
                raise SkillValidationError("files keys and values must be strings")
            self._assert_safe_relpath(rel)
            encoded = content.encode("utf-8")
            if len(encoded) > MAX_FILE_BYTES:
                raise SkillValidationError(
                    f"File '{rel}' exceeds {MAX_FILE_BYTES} bytes"
                )
            total += len(encoded)
            if total > MAX_TOTAL_BYTES:
                raise SkillValidationError(f"Skill exceeds {MAX_TOTAL_BYTES} bytes total")
            normalized[rel] = content

        fm_name, _ = parse_skill_frontmatter(normalized[SKILL_MD])
        if fm_name is not None and fm_name != name:
            raise SkillValidationError(
                f"Frontmatter name '{fm_name}' must match skill name '{name}'"
            )
        return normalized

    def _assert_safe_relpath(self, rel: str) -> None:
        if not rel or rel.startswith("/") or rel.startswith("\\"):
            raise SkillValidationError(f"Invalid path '{rel}'")
        parts = Path(rel).parts
        if ".." in parts or any(p.startswith("/") for p in parts):
            raise SkillValidationError(f"Invalid path '{rel}'")
        # Reject absolute Windows-style and empty segments.
        if Path(rel).is_absolute() or any(p == "" for p in parts):
            raise SkillValidationError(f"Invalid path '{rel}'")

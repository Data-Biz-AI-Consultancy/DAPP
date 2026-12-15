"""LocalSkillsStore — Cursor-style skill dirs under SKILLS_ROOT."""

from __future__ import annotations

import io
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
from src.ai.skills.validation import (
    MAX_FILE_BYTES,
    SKILL_MD,
    assert_safe_relpath,
    enforce_read_caps,
    validate_skill_files,
    validate_skill_name,
)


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
        validate_skill_name(name)
        normalized = validate_skill_files(name, files)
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
                    assert_safe_relpath(rel)
                    zf.write(path, arcname=f"{name}/{rel}")
        except SkillValidationError:
            raise
        except OSError as exc:
            raise SkillsStoreError(f"Failed to zip skill '{name}': {exc}") from exc
        return buf.getvalue()

    def zip_all_bytes(self) -> bytes:
        """Zip every skill dir under the root. Empty store → valid empty zip."""
        buf = io.BytesIO()
        try:
            with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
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
                    name = entry.name
                    for path in sorted(entry.rglob("*")):
                        if path.is_symlink():
                            continue
                        if not path.is_file():
                            continue
                        rel = path.relative_to(entry).as_posix()
                        assert_safe_relpath(rel)
                        zf.write(path, arcname=f"{name}/{rel}")
        except SkillValidationError:
            raise
        except SkillsStoreError:
            raise
        except OSError as exc:
            raise SkillsStoreError(f"Failed to zip all skills: {exc}") from exc
        return buf.getvalue()

    def _skill_dir(self, name: str) -> Path:
        validate_skill_name(name)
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
                    raise SkillValidationError(
                        "Symlinks are not allowed in skill packages"
                    )
                if not path.is_file():
                    continue
                rel = path.relative_to(skill_dir).as_posix()
                assert_safe_relpath(rel)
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
        enforce_read_caps(files)
        return files

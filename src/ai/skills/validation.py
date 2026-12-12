"""Shared skill package validation (local volume and S3 backends)."""

from __future__ import annotations

import re
from pathlib import Path

from src.ai.skills.errors import SkillValidationError
from src.ai.skills.frontmatter import parse_skill_frontmatter

NAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$|^[a-z0-9]$")
MAX_FILES = 20
MAX_FILE_BYTES = 256 * 1024
MAX_TOTAL_BYTES = 1024 * 1024
SKILL_MD = "SKILL.md"


def validate_skill_name(name: str) -> None:
    if not name or not NAME_RE.match(name) or len(name) > 64:
        raise SkillValidationError(
            "Skill name must be lowercase letters, digits, and hyphens "
            "(≤64 chars; cannot start/end with hyphen)"
        )


def assert_safe_relpath(rel: str) -> None:
    if not rel or rel.startswith("/") or rel.startswith("\\"):
        raise SkillValidationError(f"Invalid path '{rel}'")
    parts = Path(rel).parts
    if ".." in parts or any(p.startswith("/") for p in parts):
        raise SkillValidationError(f"Invalid path '{rel}'")
    if Path(rel).is_absolute() or any(p == "" for p in parts):
        raise SkillValidationError(f"Invalid path '{rel}'")


def validate_skill_files(name: str, files: dict[str, str]) -> dict[str, str]:
    """Normalize and validate a files map. Requires ``SKILL.md``; companions OK."""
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
        assert_safe_relpath(rel)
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


def enforce_read_caps(files: dict[str, str]) -> None:
    """Apply size/count caps to an already-read files map."""
    if len(files) > MAX_FILES:
        raise SkillValidationError(f"Skill has more than {MAX_FILES} files")
    total = sum(len(v.encode("utf-8")) for v in files.values())
    if total > MAX_TOTAL_BYTES:
        raise SkillValidationError(f"Skill exceeds {MAX_TOTAL_BYTES} bytes total")

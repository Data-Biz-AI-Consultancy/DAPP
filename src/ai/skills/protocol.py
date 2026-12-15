"""SkillsStore protocol — routes talk to this, not to pathlib."""

from __future__ import annotations

from typing import Optional, Protocol, TypedDict


class SkillSummary(TypedDict):
    name: str
    description: Optional[str]


class SkillPackage(TypedDict):
    name: str
    description: Optional[str]
    files: dict[str, str]


class SkillsStore(Protocol):
    """Backend for skill packages (local volume or S3 ``hermes/{id}/skills/{name}/``)."""

    def list(self) -> list[SkillSummary]:
        """List skills with name + description from SKILL.md frontmatter."""
        ...

    def get(self, name: str) -> SkillPackage:
        """Return one skill as a files map. Raises SkillNotFoundError."""
        ...

    def put(self, name: str, files: dict[str, str]) -> SkillPackage:
        """Upsert a skill package. Raises SkillValidationError on bad input."""
        ...

    def delete(self, name: str) -> None:
        """Remove a skill directory. Raises SkillNotFoundError if missing."""
        ...

    def zip_bytes(self, name: str) -> bytes:
        """Zip the skill directory. Raises SkillNotFoundError if missing."""
        ...

    def zip_all_bytes(self) -> bytes:
        """Zip the entire skills tree (each skill as a top-level folder).

        Empty store → valid empty zip (no skill directories).
        """
        ...

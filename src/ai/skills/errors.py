"""Shared skills store errors (safe for HTTP detail)."""

from __future__ import annotations


class SkillsStoreError(RuntimeError):
    """Skills store IO failed. The message is safe to return to callers."""


class SkillNotFoundError(LookupError):
    """Requested skill name does not exist in the store."""


class SkillValidationError(ValueError):
    """Skill package or path failed validation."""

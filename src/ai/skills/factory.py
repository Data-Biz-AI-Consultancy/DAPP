"""Skills store factory — ``SKILLS_BACKEND=local|s3`` (default local)."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from src.ai.skills.errors import SkillsStoreError
from src.ai.skills.local import LocalSkillsStore
from src.ai.skills.protocol import SkillsStore


@lru_cache(maxsize=1)
def get_skills_store() -> SkillsStore:
    """Return the configured SkillsStore (local volume or S3 lake prefix)."""
    backend = os.getenv("SKILLS_BACKEND", "local").strip().lower() or "local"
    if backend == "local":
        raw = os.getenv("SKILLS_ROOT", "").strip()
        if not raw:
            raise SkillsStoreError("SKILLS_ROOT is not configured")
        return LocalSkillsStore(Path(raw))
    if backend == "s3":
        from src.ai.skills.s3 import S3SkillsStore

        return S3SkillsStore()
    raise SkillsStoreError(
        f"Unknown SKILLS_BACKEND '{backend}' (expected 'local' or 's3')"
    )


def clear_skills_store_cache() -> None:
    """Drop the cached store (tests that change SKILLS_ROOT / SKILLS_BACKEND)."""
    get_skills_store.cache_clear()

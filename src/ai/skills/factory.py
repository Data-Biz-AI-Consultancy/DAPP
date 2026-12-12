"""Skills store factory — local volume now; object-store swap later."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from src.ai.skills.errors import SkillsStoreError
from src.ai.skills.local import LocalSkillsStore
from src.ai.skills.protocol import SkillsStore


@lru_cache(maxsize=1)
def get_skills_store() -> SkillsStore:
    """Return the configured SkillsStore (LocalSkillsStore from SKILLS_ROOT)."""
    raw = os.getenv("SKILLS_ROOT", "").strip()
    if not raw:
        raise SkillsStoreError("SKILLS_ROOT is not configured")
    root = Path(raw)
    return LocalSkillsStore(root)


def clear_skills_store_cache() -> None:
    """Drop the cached store (tests that change SKILLS_ROOT)."""
    get_skills_store.cache_clear()

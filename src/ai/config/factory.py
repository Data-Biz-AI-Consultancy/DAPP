"""Soul store factory — lake by default; in-memory for tests."""

from __future__ import annotations

import os
from functools import lru_cache

from src.ai.config.store import InMemorySoulStore, LakeSoulStore, SoulStore


@lru_cache(maxsize=1)
def get_soul_store() -> SoulStore:
    """Return the configured SoulStore.

    ``CONFIG_SOUL_BACKEND=memory`` selects the in-memory store (tests).
    Default is lake via ``hermes/{instance}/config/soul.json``.
    """
    backend = (
        os.getenv("CONFIG_SOUL_BACKEND", "lake").strip().lower() or "lake"
    )
    if backend == "memory":
        return InMemorySoulStore()
    if backend in ("lake", "s3"):
        return LakeSoulStore()
    # Legacy alias kept for old env files during transition.
    if backend in ("postgres", "pg", "db"):
        return LakeSoulStore()
    raise RuntimeError(
        f"Unknown CONFIG_SOUL_BACKEND '{backend}' "
        "(expected 'lake' or 'memory')"
    )


def clear_soul_store_cache() -> None:
    """Drop the cached store (tests that change CONFIG_SOUL_BACKEND)."""
    get_soul_store.cache_clear()

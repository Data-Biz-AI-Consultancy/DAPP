"""Soul store factory — Postgres by default; in-memory for tests."""

from __future__ import annotations

import os
from functools import lru_cache

from src.ai.config.store import InMemorySoulStore, PostgresSoulStore, SoulStore


@lru_cache(maxsize=1)
def get_soul_store() -> SoulStore:
    """Return the configured SoulStore.

    ``CONFIG_SOUL_BACKEND=memory`` selects the in-memory store (tests).
    Default is Postgres via ``DATABASE_URL`` / ``get_vector_db_engine``.
    """
    backend = (
        os.getenv("CONFIG_SOUL_BACKEND", "postgres").strip().lower() or "postgres"
    )
    if backend == "memory":
        return InMemorySoulStore()
    if backend in ("postgres", "pg", "db"):
        return PostgresSoulStore()
    raise RuntimeError(
        f"Unknown CONFIG_SOUL_BACKEND '{backend}' "
        "(expected 'postgres' or 'memory')"
    )


def clear_soul_store_cache() -> None:
    """Drop the cached store (tests that change CONFIG_SOUL_BACKEND)."""
    get_soul_store.cache_clear()

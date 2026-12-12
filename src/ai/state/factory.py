"""Agent KV store factory — Postgres by default; in-memory for tests."""

from __future__ import annotations

import os
from functools import lru_cache

from src.ai.state.store import AgentKvStore, InMemoryAgentKvStore, PostgresAgentKvStore


@lru_cache(maxsize=1)
def get_agent_kv_store() -> AgentKvStore:
    """Return the configured AgentKvStore.

    ``STATE_KV_BACKEND=memory`` selects the in-memory store (tests).
    Default is Postgres via ``DATABASE_URL`` / ``get_vector_db_engine``.
    """
    backend = os.getenv("STATE_KV_BACKEND", "postgres").strip().lower() or "postgres"
    if backend == "memory":
        return InMemoryAgentKvStore()
    if backend in ("postgres", "pg", "db"):
        return PostgresAgentKvStore()
    raise RuntimeError(
        f"Unknown STATE_KV_BACKEND '{backend}' (expected 'postgres' or 'memory')"
    )


def clear_agent_kv_store_cache() -> None:
    """Drop the cached store (tests that change STATE_KV_BACKEND)."""
    get_agent_kv_store.cache_clear()

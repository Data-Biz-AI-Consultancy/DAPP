"""Agent KV store factory — lake by default; in-memory for tests."""

from __future__ import annotations

import os
from functools import lru_cache

from src.ai.state.store import AgentKvStore, InMemoryAgentKvStore, LakeAgentKvStore


@lru_cache(maxsize=1)
def get_agent_kv_store() -> AgentKvStore:
    """Return the configured AgentKvStore.

    ``STATE_KV_BACKEND=memory`` selects the in-memory store (tests).
    Default is lake via ``hermes/{instance}/state/{namespace}/{key}.json``.
    """
    backend = os.getenv("STATE_KV_BACKEND", "lake").strip().lower() or "lake"
    if backend == "memory":
        return InMemoryAgentKvStore()
    if backend in ("lake", "s3"):
        return LakeAgentKvStore()
    if backend in ("postgres", "pg", "db"):
        return LakeAgentKvStore()
    raise RuntimeError(
        f"Unknown STATE_KV_BACKEND '{backend}' (expected 'lake' or 'memory')"
    )


def clear_agent_kv_store_cache() -> None:
    """Drop the cached store (tests that change STATE_KV_BACKEND)."""
    get_agent_kv_store.cache_clear()

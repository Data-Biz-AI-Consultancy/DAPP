"""Memory-plane readiness for /memory callers and /readyz."""

from __future__ import annotations

import logging

from sqlalchemy import text

from src.ai.hermes_layout import memory_backend
from src.ai.vectordb.bootstrap import ensure_schema, vector_extension_present
from src.utils.db_clients import get_vector_db_engine

logger = logging.getLogger("dapp.memory.health")


def memory_health() -> dict:
    """Report whether the configured memory backend can be used. Never includes secrets."""
    backend = memory_backend()
    if backend == "memory":
        return {"status": "ok", "backend": "memory"}
    return _postgres_health()


def memory_ready() -> tuple[bool, str | None]:
    """Return (ready, reason) for probes."""
    body = memory_health()
    if body.get("status") == "ok":
        return True, None
    return False, "pgvector memories not ready"


def _postgres_health() -> dict:
    try:
        engine = get_vector_db_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        ensure_schema()
        ready = vector_extension_present()
        return {
            "status": "ok" if ready else "degraded",
            "database": "up",
            "vector_extension": ready,
            "backend": "postgres",
        }
    except Exception:
        logger.warning("memory health check failed: database_unreachable")
        return {
            "status": "not_ready",
            "database": "down",
            "vector_extension": False,
            "backend": "postgres",
        }

"""VectorDB readiness for /memory callers and the memory_health MCP tool."""

from __future__ import annotations

import logging

from sqlalchemy import text

from src.utils.db_clients import get_vector_db_engine

logger = logging.getLogger("dapp.memory.health")

_EXTENSION_SQL = text(
    "SELECT 1 FROM pg_catalog.pg_extension WHERE extname = 'vector'"
)


def memory_health() -> dict:
    """SELECT 1 plus the vector extension. Never includes a connection string."""
    engine = get_vector_db_engine()
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            extension = conn.execute(_EXTENSION_SQL).first()
        ready = extension is not None
        return {
            "status": "ok" if ready else "degraded",
            "database": "up",
            "vector_extension": ready,
        }
    except Exception:
        logger.warning("memory health check failed: %s", "database_unreachable")
        return {
            "status": "not_ready",
            "database": "down",
            "vector_extension": False,
        }
    finally:
        engine.dispose()

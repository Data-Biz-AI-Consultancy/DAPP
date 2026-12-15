"""Lake memory readiness for /memory callers."""

from __future__ import annotations

import logging

from src.utils import lake_s3

logger = logging.getLogger("dapp.memory.health")


def memory_health() -> dict:
    """Report whether lake-backed memories can be used. Never includes secrets."""
    if not lake_s3.lake_configured():
        return {
            "status": "not_ready",
            "lake": "not_configured",
            "backend": "lake",
        }
    try:
        settings = lake_s3.get_lake_settings()
        return {
            "status": "ok",
            "lake": "configured",
            "bucket": settings.bucket,
            "backend": "lake",
        }
    except Exception:
        logger.warning("memory health check failed: lake_unreachable")
        return {
            "status": "not_ready",
            "lake": "down",
            "backend": "lake",
        }

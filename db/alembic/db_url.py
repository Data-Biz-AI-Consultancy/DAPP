"""Resolve VectorDB SQLAlchemy URL from environment (Alembic + local tooling)."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_local_env() -> None:
    """Load repo-root `.env` when present (local dev only)."""
    load_dotenv(_repo_root() / ".env", override=False)


def get_database_url() -> str:
    """VectorDB URL: VECTOR_DATABASE_URL, then DATABASE_URL (never SOURCE_DATABASE_URL)."""
    load_local_env()
    url = os.getenv("VECTOR_DATABASE_URL") or os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "Set DATABASE_URL or VECTOR_DATABASE_URL for VectorDB Alembic migrations"
        )
    return url

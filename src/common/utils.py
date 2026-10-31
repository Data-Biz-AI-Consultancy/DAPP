"""Compatibility facade for olap scripts: `from common.utils import ...`."""

from utils.db import (
    setup_logging,
    get_db_engine,
    get_postgres_engine,
    create_motherduck_pipeline,
    create_postgres_pipeline,
    get_http_headers,
)

__all__ = [
    "setup_logging",
    "get_db_engine",
    "get_postgres_engine",
    "create_motherduck_pipeline",
    "create_postgres_pipeline",
    "get_http_headers",
]

"""Utility helpers for DAPP (DB clients, MotherDuck pipelines, HTTP headers)."""

from .db_clients import (
    create_motherduck_pipeline,
    create_postgres_pipeline,
    create_source_postgres_pipeline,
    get_db_engine,
    get_http_headers,
    get_postgres_engine,
    get_source_db_engine,
    get_vector_db_engine,
    setup_logging,
)

__all__ = [
    "setup_logging",
    "get_source_db_engine",
    "get_vector_db_engine",
    "create_motherduck_pipeline",
    "create_source_postgres_pipeline",
    # aliases
    "get_db_engine",
    "get_postgres_engine",
    "create_postgres_pipeline",
    "get_http_headers",
]

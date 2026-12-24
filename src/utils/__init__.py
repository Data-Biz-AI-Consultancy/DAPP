"""Utility helpers for DAPP (DB clients, MotherDuck pipelines, lake S3, HTTP headers)."""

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
from .lake_s3 import (
    LakeNotConfiguredError,
    get_bucket_name,
    get_hermes_instance_id,
    get_lake_s3_client,
    get_lake_s3_config,
    get_s3_client,
    get_skills_backend,
    hermes_prefix,
    lake_configured,
    raw_prefix,
    skills_prefix,
    warehouse_prefix,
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
    # private data lake
    "LakeNotConfiguredError",
    "lake_configured",
    "get_lake_s3_config",
    "get_lake_s3_client",
    "get_s3_client",
    "get_bucket_name",
    "get_skills_backend",
    "get_hermes_instance_id",
    "warehouse_prefix",
    "raw_prefix",
    "skills_prefix",
    "hermes_prefix",
]

"""Runtime DB / MotherDuck clients (engines + dlt destinations).

Memories / soul / state / skill search live on the private lake — not Postgres.
``SOURCE_DATABASE_URL`` remains the ops/source Postgres for OLAP PG→MD sync
(and the legacy reverse_etl CLI). Public MD move-out is ``POST /run/offload`` → lake.
"""

import logging
import os
import sys

from sqlalchemy import create_engine


def setup_logging(name: str) -> logging.Logger:
    """Sets up standardized logging across services."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


def require_source_database_url(env_var: str = "SOURCE_DATABASE_URL") -> str:
    """Return SOURCE_DATABASE_URL or raise. Never falls back to another DATABASE_URL."""
    pg_url = (os.getenv(env_var) or "").strip()
    if not pg_url:
        raise RuntimeError(
            f"{env_var} is required for ops/source Postgres "
            "(OLAP PG→MD sync / legacy reverse ETL CLI). Set it to a reachable host "
            "(e.g. Jager service `db` on jager_network, or host.docker.internal)."
        )
    return pg_url


def get_source_db_engine(env_var: str = "SOURCE_DATABASE_URL"):
    """
    SQLAlchemy engine for *ops/source* Postgres (Jager OLTP / landing schemas).

    Requires SOURCE_DATABASE_URL. Agent durable data uses the private lake.
    """
    return create_engine(require_source_database_url(env_var))


def create_motherduck_pipeline(pipeline_name: str, dataset_name: str):
    """Creates a dlt pipeline configured for MotherDuck destination."""
    import dlt
    from dlt.destinations import motherduck

    motherduck_token = os.getenv("MOTHERDUCK_TOKEN")
    motherduck_database = os.getenv("MOTHERDUCK_DATABASE", "staging")

    if not motherduck_token:
        logging.error("MOTHERDUCK_TOKEN environment variable is not set")
        sys.exit(1)

    os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"

    return dlt.pipeline(
        pipeline_name=pipeline_name,
        destination=motherduck(
            credentials={
                "database": motherduck_database,
                "password": motherduck_token,
            },
            loader_file_format="jsonl",
        ),
        dataset_name=dataset_name,
    )


def create_source_postgres_pipeline(pipeline_name: str, dataset_name: str):
    """Creates a dlt pipeline that writes into ops/source Postgres."""
    import dlt
    from dlt.destinations import postgres

    os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"
    db_url = require_source_database_url()
    return dlt.pipeline(
        pipeline_name=pipeline_name,
        destination=postgres(credentials=db_url),
        dataset_name=dataset_name,
    )


def get_http_headers() -> dict:
    """Returns standard HTTP headers for scraping/ingestion requests."""
    return {"User-Agent": "DAPP/1.0 (Data-Biz-AI-Consultancy)"}


# Back-compat aliases (prefer the explicit names above).
get_db_engine = get_source_db_engine
get_postgres_engine = get_source_db_engine
create_postgres_pipeline = create_source_postgres_pipeline

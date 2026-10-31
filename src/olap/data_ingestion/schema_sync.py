"""Sync Postgres schema tables into MotherDuck via dlt (merge on primary key)."""

from __future__ import annotations

import os
import sys
from typing import Dict, List, Optional, Sequence, Union

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import dlt
from sqlalchemy import text

from utils import create_motherduck_pipeline, get_source_db_engine, setup_logging

PrimaryKey = Union[str, Sequence[str]]


def _table_resource(
    engine,
    schema: str,
    table: str,
    primary_key: PrimaryKey,
    columns: Optional[Dict] = None,
):
    pk = list(primary_key) if isinstance(primary_key, (list, tuple)) else primary_key

    @dlt.resource(
        name=table,
        write_disposition="merge",
        primary_key=pk,
        columns=columns or {},
    )
    def _load():
        with engine.connect() as conn:
            result = conn.execute(text(f'SELECT * FROM "{schema}"."{table}"'))
            for row in result:
                yield dict(row._mapping)

    return _load


def sync_schema_to_motherduck(
    *,
    schema: str,
    pipeline_name: str,
    tables: Dict[str, PrimaryKey],
    json_columns: Optional[Dict[str, Dict]] = None,
) -> None:
    """
    Copy listed tables from Postgres `schema` into MotherDuck dataset of the same name.

    tables: { table_name: primary_key } where primary_key is str or list[str]
    json_columns: optional { table_name: { col: {"data_type": "json"}, ... } }
    """
    logger = setup_logging(pipeline_name.replace("_", "-"))
    logger.info("Connecting to source Postgres for schema=%s", schema)
    engine = get_source_db_engine()
    json_columns = json_columns or {}

    resources: List = []
    for table, pk in tables.items():
        resources.append(
            _table_resource(
                engine,
                schema,
                table,
                pk,
                columns=json_columns.get(table),
            )
        )

    logger.info(
        "Starting MotherDuck sync pipeline=%s tables=%s",
        pipeline_name,
        list(tables),
    )
    pipeline = create_motherduck_pipeline(
        pipeline_name=pipeline_name,
        dataset_name=schema,
    )
    load_info = pipeline.run(resources)
    logger.info("Pipeline completed:\n%s", load_info)

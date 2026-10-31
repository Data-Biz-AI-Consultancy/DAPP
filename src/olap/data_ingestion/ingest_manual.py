"""Postgres s_manual.v_manual_records → MotherDuck s_manual (replace snapshot of consolidated view)."""

import os
import sys

import dlt
from sqlalchemy import text

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from utils import create_motherduck_pipeline, get_source_db_engine, setup_logging

logger = setup_logging("ingest-manual")


def run_ingestion():
    engine = get_source_db_engine()

    @dlt.resource(
        name="v_manual_records",
        write_disposition="replace",
        columns={
            "payload": {"data_type": "json"},
        },
    )
    def get_manual_records():
        with engine.connect() as conn:
            # View may be empty until refresh_manual_records_view has run.
            result = conn.execute(
                text("SELECT source_table, payload FROM s_manual.v_manual_records")
            )
            for row in result:
                yield dict(row._mapping)

    pipeline = create_motherduck_pipeline(
        pipeline_name="manual_ingestion",
        dataset_name="s_manual",
    )
    load_info = pipeline.run([get_manual_records])
    logger.info("Pipeline completed:\n%s", load_info)


if __name__ == "__main__":
    run_ingestion()

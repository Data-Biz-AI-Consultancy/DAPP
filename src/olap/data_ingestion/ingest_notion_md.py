"""Postgres s_notion → MotherDuck s_notion."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.dirname(__file__))

from schema_sync import sync_schema_to_motherduck


def run_ingestion():
    sync_schema_to_motherduck(
        schema="s_notion",
        pipeline_name="notion_ingestion",
        tables={
            "databases_monitored": "database_id",
            "pages": "id",
            "meeting_notes": "id",
        },
        json_columns={
            "pages": {"properties": {"data_type": "json"}},
            "meeting_notes": {"properties": {"data_type": "json"}},
        },
    )


if __name__ == "__main__":
    run_ingestion()

"""Postgres s_meetup → MotherDuck s_meetup."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.dirname(__file__))

from schema_sync import sync_schema_to_motherduck


def run_ingestion():
    sync_schema_to_motherduck(
        schema="s_meetup",
        pipeline_name="meetup_ingestion",
        tables={
            "searches_monitored": "id",
            "search_results": "id",
        },
    )


if __name__ == "__main__":
    run_ingestion()

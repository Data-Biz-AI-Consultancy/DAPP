"""Postgres s_wordpress → MotherDuck s_wordpress."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.dirname(__file__))

from schema_sync import sync_schema_to_motherduck


def run_ingestion():
    sync_schema_to_motherduck(
        schema="s_wordpress",
        pipeline_name="wordpress_ingestion",
        tables={
            "feeds_monitored": "id",
            "posts": "id",
        },
    )


if __name__ == "__main__":
    run_ingestion()

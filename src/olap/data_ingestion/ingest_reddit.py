"""Postgres s_reddit → MotherDuck s_reddit."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.dirname(__file__))

from schema_sync import sync_schema_to_motherduck


def run_ingestion():
    sync_schema_to_motherduck(
        schema="s_reddit",
        pipeline_name="reddit_ingestion",
        tables={
            "subreddits_monitored": "id",
            "posts": "id",
            "comments": "id",
        },
    )


if __name__ == "__main__":
    run_ingestion()

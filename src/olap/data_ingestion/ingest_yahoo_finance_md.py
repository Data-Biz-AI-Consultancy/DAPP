"""Postgres s_yahoo_finance → MotherDuck s_yahoo_finance."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.dirname(__file__))

from schema_sync import sync_schema_to_motherduck


def run_ingestion():
    sync_schema_to_motherduck(
        schema="s_yahoo_finance",
        pipeline_name="yahoo_finance_ingestion",
        tables={
            "stock_prices": "id",
        },
    )


if __name__ == "__main__":
    run_ingestion()

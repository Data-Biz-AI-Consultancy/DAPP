"""Postgres s_euro_stat → MotherDuck s_euro_stat (incl. FX rates)."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.dirname(__file__))

from schema_sync import sync_schema_to_motherduck


def run_ingestion():
    sync_schema_to_motherduck(
        schema="s_euro_stat",
        pipeline_name="eurostat_ingestion",
        tables={
            "regional_gdp": "id",
            "regional_crime_rates": "id",
            "inflation": "id",
            "quarterly_gdp": "id",
            "unemployment": "id",
            "house_price_index": "id",
            "fx_rates": "id",
        },
    )


if __name__ == "__main__":
    run_ingestion()

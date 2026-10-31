"""OLTP ingest routes — Notion → ops Postgres (SOURCE_DATABASE_URL).

WordPress / Yahoo / Eurostat live under OLAP MotherDuck ingest
(`src/olap/data_ingestion/`), not OLTP.
"""

from typing import Optional

from fastapi import APIRouter

from src.api.pipeline_runner import run_pipeline_command

router = APIRouter()


@router.post("/ingest_notion_manual")
async def run_oltp_ingest_notion_manual():
    return run_pipeline_command(
        ["python", "oltp/ingest_notion_manual.py"], "oltp_ingest_notion_manual"
    )


@router.post("/ingest_notion")
async def run_oltp_ingest_notion(
    database_id: Optional[str] = None,
    full_ingestion: bool = False,
    lookback_days: Optional[int] = 7,
):
    cmd = ["python", "oltp/ingest_notion.py"]
    if database_id:
        cmd.append(database_id)
    if full_ingestion:
        cmd.append("--full")
    if lookback_days is not None:
        cmd.append(f"--lookback-days={lookback_days}")
    return run_pipeline_command(cmd, "oltp_ingest_notion")

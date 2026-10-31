"""OLTP ingest routes — write into ops Postgres (SOURCE_DATABASE_URL)."""

from typing import Optional

from fastapi import APIRouter

from src.api.pipeline_runner import run_pipeline_command

router = APIRouter()


@router.post("/ingest_wordpress")
async def run_oltp_ingest_wordpress():
    return run_pipeline_command(
        ["python", "oltp/ingest_wordpress.py"], "oltp_ingest_wordpress"
    )


@router.post("/ingest_yahoo_finance")
async def run_oltp_ingest_yahoo_finance():
    return run_pipeline_command(
        ["python", "oltp/ingest_yahoo_finance.py"], "oltp_ingest_yahoo_finance"
    )


@router.post("/ingest_eurostat_fx")
async def run_oltp_ingest_eurostat_fx():
    return run_pipeline_command(
        ["python", "oltp/ingest_eurostat_fx.py"], "oltp_ingest_eurostat_fx"
    )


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

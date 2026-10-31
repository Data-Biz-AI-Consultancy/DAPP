"""Source connector routes — external sources into ops Postgres or VectorDB staging.

Yahoo / Eurostat live under OLAP MotherDuck ingest
(`src/olap/data_ingestion/`), not connectors.
"""

from typing import Optional

from fastapi import APIRouter

from src.api.pipeline_runner import run_pipeline_command

router = APIRouter()


@router.post("/ingest_notion_manual")
async def run_connectors_ingest_notion_manual():
    return run_pipeline_command(
        ["python", "ai/connectors/ingest_notion_manual.py"],
        "connectors_ingest_notion_manual",
    )


@router.post("/ingest_notion")
async def run_connectors_ingest_notion(
    database_id: Optional[str] = None,
    full_ingestion: bool = False,
    lookback_days: Optional[int] = 7,
):
    """Notion API → ops Postgres `s_notion`."""
    cmd = ["python", "ai/connectors/ingest_notion.py"]
    if database_id:
        cmd.append(database_id)
    if full_ingestion:
        cmd.append("--full")
    if lookback_days is not None:
        cmd.append(f"--lookback-days={lookback_days}")
    return run_pipeline_command(cmd, "connectors_ingest_notion")


@router.post("/ingest_notion_vectordb")
async def run_connectors_ingest_notion_vectordb():
    """Ops `s_notion.pages` → VectorDB `m_staging.notion_pages`."""
    return run_pipeline_command(
        ["python", "ai/connectors/ingest_notion_vectordb.py"],
        "connectors_ingest_notion_vectordb",
    )


@router.post("/ingest_substack")
async def run_connectors_ingest_substack():
    """Substack RSS → VectorDB `m_staging.substack_posts`."""
    return run_pipeline_command(
        ["python", "ai/connectors/ingest_substack.py"],
        "connectors_ingest_substack",
    )

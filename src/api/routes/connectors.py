"""Source connector routes — Notion / Substack into ops Postgres or VectorDB staging.

Yahoo / Eurostat live under OLAP MotherDuck ingest
(`src/olap/data_ingestion/`), not connectors.
"""

from typing import Optional

from fastapi import APIRouter

from src.api.pipeline_runner import run_pipeline_command

router = APIRouter()

_NOTION = ["python", "-m", "ai.connectors.notion"]
_SUBSTACK = ["python", "ai/connectors/substack.py"]


@router.post("/notion")
async def run_connectors_notion(
    mode: str = "ops",
    database_id: Optional[str] = None,
    full_ingestion: bool = False,
    lookback_days: Optional[int] = 7,
):
    """Notion connector. ``mode``: ops | manual | vectordb."""
    mode_norm = (mode or "ops").strip().lower()
    if mode_norm == "ops":
        cmd = [*_NOTION, "ops"]
        if database_id:
            cmd.append(database_id)
        if full_ingestion:
            cmd.append("--full")
        if lookback_days is not None:
            cmd.append(f"--lookback-days={lookback_days}")
        return run_pipeline_command(cmd, "connectors_notion_ops")
    if mode_norm == "manual":
        return run_pipeline_command([*_NOTION, "manual"], "connectors_notion_manual")
    if mode_norm in {"vectordb", "vector", "staging"}:
        return run_pipeline_command([*_NOTION, "vectordb"], "connectors_notion_vectordb")
    return {
        "status": "error",
        "detail": f"Unknown Notion mode {mode!r}; use ops|manual|vectordb",
    }


@router.post("/substack")
async def run_connectors_substack():
    """Substack RSS → VectorDB ``m_staging.substack_posts``."""
    return run_pipeline_command(_SUBSTACK, "connectors_substack")


# --- Legacy aliases (n8n / older clients) ---


@router.post("/ingest_notion_manual")
async def run_connectors_ingest_notion_manual():
    return run_pipeline_command([*_NOTION, "manual"], "connectors_notion_manual")


@router.post("/ingest_notion")
async def run_connectors_ingest_notion(
    database_id: Optional[str] = None,
    full_ingestion: bool = False,
    lookback_days: Optional[int] = 7,
):
    return await run_connectors_notion(
        mode="ops",
        database_id=database_id,
        full_ingestion=full_ingestion,
        lookback_days=lookback_days,
    )


@router.post("/ingest_notion_vectordb")
async def run_connectors_ingest_notion_vectordb():
    return run_pipeline_command([*_NOTION, "vectordb"], "connectors_notion_vectordb")


@router.post("/ingest_substack")
async def run_connectors_ingest_substack():
    return run_pipeline_command(_SUBSTACK, "connectors_substack")

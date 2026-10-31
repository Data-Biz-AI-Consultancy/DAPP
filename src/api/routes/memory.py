from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from src.api.pipeline_runner import run_pipeline_command

router = APIRouter()


class MemorySearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    sources: list[str] = Field(
        default_factory=lambda: ["notion_pages", "substack_posts", "linkedin_posts"]
    )
    limit: int = Field(default=8, ge=1, le=50)


class StubJobResponse(BaseModel):
    status: str = "not_implemented"
    detail: str


class JobResponse(BaseModel):
    status: str
    detail: str
    result: Optional[dict] = None


@router.post("/ingest/{source}", response_model=JobResponse)
async def ingest_source(source: str) -> JobResponse:
    """Deprecated aliases — prefer POST /run/connectors/ingest_*."""
    if source in {"notion", "notion_pages"}:
        payload = run_pipeline_command(
            ["python", "ai/connectors/ingest_notion_vectordb.py"],
            "connectors_ingest_notion_vectordb",
        )
        return JobResponse(
            status=payload.get("status", "success"),
            detail="Notion pages staged into m_staging.notion_pages "
            "(alias of POST /run/connectors/ingest_notion_vectordb)",
            result={
                "duration_seconds": payload.get("duration_seconds"),
                "stdout": payload.get("stdout"),
            },
        )
    if source in {"substack", "substack_posts"}:
        payload = run_pipeline_command(
            ["python", "ai/connectors/ingest_substack.py"],
            "connectors_ingest_substack",
        )
        return JobResponse(
            status=payload.get("status", "success"),
            detail="Substack posts staged into m_staging.substack_posts "
            "(alias of POST /run/connectors/ingest_substack)",
            result={
                "duration_seconds": payload.get("duration_seconds"),
                "stdout": payload.get("stdout"),
            },
        )
    return JobResponse(
        status="not_implemented",
        detail=f"Memory ingest for '{source}' is stubbed; use /run/connectors for sources.",
    )


@router.post("/embed", response_model=StubJobResponse)
async def embed_pending() -> StubJobResponse:
    """Embed pending m_staging rows into m_embeddings."""
    return StubJobResponse(detail="Memory embed job is stubbed.")


@router.post("/distill", response_model=StubJobResponse)
async def distill_facts() -> StubJobResponse:
    """Write distillation facts into m_fact."""
    return StubJobResponse(detail="Memory distill job is stubbed.")


@router.post("/episodic", response_model=StubJobResponse)
async def extract_episodic() -> StubJobResponse:
    """Write episodic events into m_episodic."""
    return StubJobResponse(detail="Memory episodic job is stubbed.")


@router.post("/search", response_model=StubJobResponse)
async def search_memories(body: MemorySearchRequest) -> StubJobResponse:
    """Semantic / hybrid memory search (stub)."""
    return StubJobResponse(
        detail=f"Memory search stubbed for query={body.query!r} limit={body.limit}."
    )

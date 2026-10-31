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
    """Pull or accept source content into m_staging."""
    if source in {"notion", "notion_pages"}:
        payload = run_pipeline_command(
            ["python", "memory/ingest_notion.py"],
            "memory_ingest_notion",
        )
        return JobResponse(
            status=payload.get("status", "success"),
            detail="Notion pages staged into m_staging.notion_pages",
            result={
                "duration_seconds": payload.get("duration_seconds"),
                "stdout": payload.get("stdout"),
            },
        )
    if source in {"substack", "substack_posts"}:
        payload = run_pipeline_command(
            ["python", "memory/ingest_substack.py"],
            "memory_ingest_substack",
        )
        return JobResponse(
            status=payload.get("status", "success"),
            detail="Substack posts staged into m_staging.substack_posts",
            result={
                "duration_seconds": payload.get("duration_seconds"),
                "stdout": payload.get("stdout"),
            },
        )
    return JobResponse(
        status="not_implemented",
        detail=f"Memory ingest for '{source}' is stubbed; VectorDB schemas are ready.",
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
async def search_memory(body: MemorySearchRequest) -> StubJobResponse:
    """Similarity search over m_embeddings."""
    return StubJobResponse(
        detail=f"Memory search is stubbed (query length={len(body.query)}, limit={body.limit})."
    )

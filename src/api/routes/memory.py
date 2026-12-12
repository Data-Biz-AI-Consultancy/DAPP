import asyncio
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.ai.memory.embed_job import run_embed_job
from src.ai.memory.errors import MemoryStoreError, UnknownSourceError
from src.ai.memory.search import search_memories
from src.api.pipeline_runner import run_pipeline_command

router = APIRouter()

_NOTION = ["python", "-m", "ai.connectors.notion"]
_SUBSTACK = ["python", "ai/connectors/substack.py"]


class MemorySearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    sources: list[str] = Field(
        default_factory=lambda: ["notion_pages", "substack_posts", "linkedin_posts"]
    )
    limit: int = Field(default=8, ge=1, le=50)


class MemorySearchHit(BaseModel):
    id: str
    source: str
    content: Optional[str] = None
    metadata: dict = Field(default_factory=dict)
    score: float


class MemorySearchResponse(BaseModel):
    status: str = "success"
    query: str
    results: list[MemorySearchHit]


class StubJobResponse(BaseModel):
    status: str = "not_implemented"
    detail: str


class EmbedJobResponse(BaseModel):
    status: str
    detail: str
    embedded: dict[str, int] = Field(default_factory=dict)
    skipped_empty: int = 0
    duration_seconds: Optional[float] = None
    limit: Optional[int] = None


class JobResponse(BaseModel):
    status: str
    detail: str
    result: Optional[dict] = None


@router.post("/ingest/{source}", response_model=JobResponse)
async def ingest_source(source: str) -> JobResponse:
    """Deprecated aliases — prefer POST /run/connectors/notion|substack."""
    if source in {"notion", "notion_pages"}:
        payload = run_pipeline_command(
            [*_NOTION, "vectordb"],
            "connectors_notion_vectordb",
        )
        return JobResponse(
            status=payload.get("status", "success"),
            detail="Notion pages staged into m_staging.notion_pages "
            "(alias of POST /run/connectors/notion?mode=vectordb)",
            result={
                "duration_seconds": payload.get("duration_seconds"),
                "stdout": payload.get("stdout"),
            },
        )
    if source in {"substack", "substack_posts"}:
        payload = run_pipeline_command(_SUBSTACK, "connectors_substack")
        return JobResponse(
            status=payload.get("status", "success"),
            detail="Substack posts staged into m_staging.substack_posts "
            "(alias of POST /run/connectors/substack)",
            result={
                "duration_seconds": payload.get("duration_seconds"),
                "stdout": payload.get("stdout"),
            },
        )
    return JobResponse(
        status="not_implemented",
        detail=f"Memory ingest for '{source}' is stubbed; use /run/connectors for sources.",
    )


@router.post("/embed", response_model=EmbedJobResponse)
async def embed_pending() -> EmbedJobResponse:
    """Embed pending m_staging rows into m_embeddings (local all-mpnet-base-v2)."""
    try:
        payload = await asyncio.to_thread(run_embed_job)
    except MemoryStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return EmbedJobResponse(**payload)


@router.post("/distill", response_model=StubJobResponse)
async def distill_facts() -> StubJobResponse:
    """Write distillation facts into m_fact."""
    return StubJobResponse(detail="Memory distill job is stubbed.")


@router.post("/episodic", response_model=StubJobResponse)
async def extract_episodic() -> StubJobResponse:
    """Write episodic events into m_episodic."""
    return StubJobResponse(detail="Memory episodic job is stubbed.")


@router.post("/search", response_model=MemorySearchResponse)
async def search_memory_route(body: MemorySearchRequest) -> MemorySearchResponse:
    """Cosine similarity search over m_embeddings."""
    try:
        payload = await asyncio.to_thread(
            search_memories,
            body.query,
            body.sources,
            body.limit,
        )
    except UnknownSourceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except MemoryStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return MemorySearchResponse(**payload)

import asyncio
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.ai.memory.embed_job import run_embed_job
from src.ai.memory.errors import MemoryStoreError, UnknownSourceError
from src.ai.memory.search import search_memories

router = APIRouter()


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

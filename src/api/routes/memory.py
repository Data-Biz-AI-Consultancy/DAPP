import asyncio
from typing import Any, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.ai.memory.distill import run_distill_job
from src.ai.memory.embed_job import run_embed_job
from src.ai.memory.episodic import run_episodic_job
from src.ai.memory.errors import LlmNotConfiguredError, MemoryStoreError, UnknownSourceError
from src.ai.memory.ingest import ingest_memories
from src.ai.memory.search import search_memories
from src.ai.memory.sources import DEFAULT_SEARCH_SOURCES

router = APIRouter()


class MemorySearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    sources: list[str] = Field(default_factory=lambda: list(DEFAULT_SEARCH_SOURCES))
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


class MemoryIngestItem(BaseModel):
    content: str = Field(..., min_length=1)
    title: Optional[str] = None
    category: Optional[str] = None
    id: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class MemoryIngestRequest(BaseModel):
    items: list[MemoryIngestItem] = Field(..., min_length=1, max_length=50)
    embed: bool = True


class MemoryIngestResponse(BaseModel):
    status: str
    detail: str
    ingested: int = 0
    embedded: int = 0
    duration_seconds: Optional[float] = None


class MemoryJobRequest(BaseModel):
    sources: Optional[list[str]] = None
    limit: Optional[int] = Field(default=None, ge=1, le=50)


class EmbedJobResponse(BaseModel):
    status: str
    detail: str
    embedded: dict[str, int] = Field(default_factory=dict)
    skipped_empty: int = 0
    duration_seconds: Optional[float] = None
    limit: Optional[int] = None


class DistillJobResponse(BaseModel):
    status: str
    detail: str
    facts_written: int = 0
    rows_scanned: int = 0
    duration_seconds: Optional[float] = None
    limit: Optional[int] = None


class EpisodicJobResponse(BaseModel):
    status: str
    detail: str
    events_written: int = 0
    rows_scanned: int = 0
    duration_seconds: Optional[float] = None
    limit: Optional[int] = None


@router.post("/ingest", response_model=MemoryIngestResponse)
async def ingest_agent_memories(body: MemoryIngestRequest) -> MemoryIngestResponse:
    """Upsert agent memories into staging.agent_memories; embed by default."""
    try:
        payload = await asyncio.to_thread(
            ingest_memories,
            [item.model_dump() for item in body.items],
            body.embed,
        )
    except MemoryStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return MemoryIngestResponse(**payload)


@router.post("/embed", response_model=EmbedJobResponse)
async def embed_pending() -> EmbedJobResponse:
    """Embed pending staging rows into embeddings (local all-mpnet-base-v2)."""
    try:
        payload = await asyncio.to_thread(run_embed_job)
    except MemoryStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return EmbedJobResponse(**payload)


@router.post("/distill", response_model=DistillJobResponse)
async def distill_facts(body: MemoryJobRequest | None = None) -> DistillJobResponse:
    """LLM-distill staging text into fact.memory_facts."""
    request = body or MemoryJobRequest()
    try:
        payload = await asyncio.to_thread(
            run_distill_job,
            request.sources,
            request.limit,
        )
    except LlmNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except UnknownSourceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except MemoryStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return DistillJobResponse(**payload)


@router.post("/episodic", response_model=EpisodicJobResponse)
async def extract_episodic(body: MemoryJobRequest | None = None) -> EpisodicJobResponse:
    """LLM-extract events from staging into episodic.memory_events."""
    request = body or MemoryJobRequest()
    try:
        payload = await asyncio.to_thread(
            run_episodic_job,
            request.sources,
            request.limit,
        )
    except LlmNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except UnknownSourceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except MemoryStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return EpisodicJobResponse(**payload)


@router.post("/search", response_model=MemorySearchResponse)
async def search_memory_route(body: MemorySearchRequest) -> MemorySearchResponse:
    """Cosine similarity search over embeddings."""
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

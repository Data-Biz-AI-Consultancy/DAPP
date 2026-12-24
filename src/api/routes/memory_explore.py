"""Knowledge Explorer routes over pgvector memories."""

from __future__ import annotations

import asyncio
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.ai.memory.errors import MemoryStoreError, UnknownTaxonomyError
from src.ai.memory.explore import get_memory, knowledge_map, memory_neighbors

router = APIRouter()


class KnowledgeMapResponse(BaseModel):
    status: str = "success"
    instance_id: str
    memory_count: int
    shown_count: int
    truncated: bool = False
    taxonomy: str | None = None
    domains: list[dict] = Field(default_factory=list)


class MemoryDetailResponse(BaseModel):
    status: str = "success"
    id: str
    title: str
    content: str | None = None
    category: str | None = None
    taxonomy: str | None = None
    ontology_concepts: list[str] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)
    primary_type: str
    created_at: str | None = None
    updated_at: str | None = None


class MemoryNeighborsResponse(BaseModel):
    status: str = "success"
    id: str
    neighbors: list[dict] = Field(default_factory=list)
    shared_concepts: list[dict] = Field(default_factory=list)


@router.get(
    "/knowledge-map",
    response_model=KnowledgeMapResponse,
    summary="Knowledge map of Hermes memories",
)
async def knowledge_map_route(
    taxonomy: str | None = Query(
        default=None,
        description=(
            "Optional CoALA taxonomy filter: episodic, semantic, "
            "procedural, or sensory"
        ),
    ),
) -> KnowledgeMapResponse:
    """Cluster stored memory embeddings into an explorer map.

    **Ownership:** AI. **Auth:** API key required.

    **When to use:** DAPP Face Knowledge Explorer, or any caller that needs
    domains, types, and memory nodes. Not cosine search (``GET /memory/search``)
    and not a clone dump (``GET /memory/export``). HTTP never returns embeddings.

    **Query:** optional ``taxonomy`` filter.

    **Success:** ``{status, instance_id, memory_count, shown_count, truncated, taxonomy, domains}``.
    **Errors:** 401; 400 unknown taxonomy; 503 store unavailable.
    """
    try:
        payload = await asyncio.to_thread(knowledge_map, taxonomy=taxonomy)
    except UnknownTaxonomyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except MemoryStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return KnowledgeMapResponse(**payload)


@router.get(
    "/{memory_id:uuid}/neighbors",
    response_model=MemoryNeighborsResponse,
    summary="Neighbor memories for Knowledge Explorer",
)
async def memory_neighbors_route(memory_id: UUID) -> MemoryNeighborsResponse:
    """Return cosine neighbors and shared-concept memories for one row.

    **Ownership:** AI. **Auth:** API key required.

    **When to use:** Draw connections for a selected memory in Face Knowledge
    Explorer. Uses the stored embedding; the response does not include vectors.

    **Success:** ``{status, id, neighbors, shared_concepts}``.
    **Errors:** 401; 404 missing memory; 503 store unavailable.
    """
    try:
        payload = await asyncio.to_thread(memory_neighbors, str(memory_id))
    except MemoryStoreError as exc:
        detail = str(exc)
        status = 404 if detail == "Memory not found" else 503
        raise HTTPException(status_code=status, detail=detail) from exc
    return MemoryNeighborsResponse(**payload)


@router.get(
    "/{memory_id:uuid}",
    response_model=MemoryDetailResponse,
    summary="Get one Hermes memory",
)
async def memory_detail_route(memory_id: UUID) -> MemoryDetailResponse:
    """Return one memory for the Face side panel.

    **Ownership:** AI. **Auth:** API key required.

    **When to use:** Open a memory from Knowledge Explorer. Not search and not
    export. The response omits the embedding.

    **Success:** ``{status, id, title, content, category, taxonomy, ontology_concepts, metadata, primary_type, created_at, updated_at}``.
    **Errors:** 401; 404 missing memory; 503 store unavailable.
    """
    try:
        payload = await asyncio.to_thread(get_memory, str(memory_id))
    except MemoryStoreError as exc:
        detail = str(exc)
        status = 404 if detail == "Memory not found" else 503
        raise HTTPException(status_code=status, detail=detail) from exc
    return MemoryDetailResponse(**payload)

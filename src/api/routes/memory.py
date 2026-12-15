import asyncio
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from src.ai.memory.errors import (
    ExportFormatError,
    MemoryStoreError,
    UnknownExportTableError,
    UnknownSourceError,
)
from src.ai.memory.export import iter_memory_export, parse_tables_param, validate_export_request
from src.ai.memory.ingest import ingest_memories
from src.ai.memory.search import search_memories
from src.ai.memory.sources import DEFAULT_SEARCH_SOURCES

router = APIRouter()


class MemorySearchHit(BaseModel):
    id: str
    source: str = Field(description="Embedding source bucket that produced the hit")
    content: Optional[str] = None
    metadata: dict = Field(default_factory=dict)
    score: float = Field(description="Cosine similarity score (higher is closer)")


class MemorySearchResponse(BaseModel):
    status: str = "success"
    query: str
    results: list[MemorySearchHit]


class MemoryIngestItem(BaseModel):
    content: str = Field(..., min_length=1, description="Memory text body")
    title: Optional[str] = Field(default=None, description="Optional short title")
    category: Optional[str] = Field(default=None, description="Optional category label")
    id: Optional[str] = Field(
        default=None, description="Optional stable id for upsert; generated if omitted"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Arbitrary JSON metadata stored with the item"
    )
    # Optional per-item overrides of the request-level actor fields.
    ingested_by: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=255,
        description="Per-item actor id override",
    )
    ingested_by_name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=255,
        description="Per-item actor display-name override",
    )


class MemoryIngestRequest(BaseModel):
    ingested_by: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Stable actor id, e.g. ricc or agent:ricc-ai-cto",
    )
    ingested_by_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Display name, e.g. Ricc the AI CTO",
    )
    items: list[MemoryIngestItem] = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Batch of memory items (1–50)",
    )
    embed: bool = Field(
        default=True,
        description="When true, write embeddings for cosine search after staging upsert",
    )


class MemoryIngestResponse(BaseModel):
    status: str
    detail: str
    ingested: int = 0
    embedded: int = 0
    duration_seconds: Optional[float] = None


@router.post(
    "/ingest",
    response_model=MemoryIngestResponse,
    summary="Ingest Hermes agent memories",
)
async def ingest_agent_memories(body: MemoryIngestRequest) -> MemoryIngestResponse:
    """Upsert agent memories into lake Hermes staging; embed by default.

    **Ownership:** AI (``hermes/{instance}/memories/``). **Auth:** API key.

    **When to use:** Write new or updated memory items for later
    ``GET /memory/search``. There is no separate embed/distill/episodic route —
    set ``embed: true`` (default) here. For a durable dump use
    ``GET /memory/export``.

    **Body:** ``ingested_by``, ``ingested_by_name``, ``items[]``, optional
    ``embed``.

    **Success:** ``{status, detail, ingested, embedded, duration_seconds?}``.
    **Errors:** 401; 503 memory store / lake unavailable.
    """
    try:
        payload = await asyncio.to_thread(
            ingest_memories,
            [item.model_dump() for item in body.items],
            body.embed,
            ingested_by=body.ingested_by,
            ingested_by_name=body.ingested_by_name,
        )
    except MemoryStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return MemoryIngestResponse(**payload)


@router.get(
    "/search",
    response_model=MemorySearchResponse,
    summary="Semantic search Hermes memories",
)
async def search_memory_route(
    query: str = Query(..., min_length=1, description="Search text"),
    sources: list[str] | None = Query(
        default=None,
        description="Embedding sources to search (repeat param). Default: all.",
    ),
    limit: int = Query(
        default=8, ge=1, le=50, description="Max hits to return (1–50)"
    ),
) -> MemorySearchResponse:
    """Cosine similarity search over lake Hermes memory embeddings.

    **Ownership:** AI. **Auth:** API key required.

    **When to use:** Retrieve relevant memories for an agent turn. Ingest first
    with ``embed: true``. Not DuckDB lake SQL (``POST /lake/query``) and not
    skill search (``GET /skills/search``).

    **Query:** ``query`` (required), optional repeated ``sources``, ``limit``.

    **Success:** ``{status, query, results[{id, source, content?, metadata, score}]}``.
    **Errors:** 401; 400 unknown source; 503 store unavailable.
    """
    chosen = list(DEFAULT_SEARCH_SOURCES) if sources is None else sources
    try:
        payload = await asyncio.to_thread(
            search_memories,
            query,
            chosen,
            limit,
        )
    except UnknownSourceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except MemoryStoreError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return MemorySearchResponse(**payload)


@router.get(
    "/export",
    summary="Export Hermes memories (stream)",
)
async def export_memory_route(
    export_format: str = Query(
        default="jsonl",
        alias="format",
        description="Export encoding: jsonl (default) or csv (facts/events only).",
    ),
    tables: str | None = Query(
        default=None,
        description=(
            "Comma-separated aliases: facts,events,staging,embeddings. "
            "Default: all four."
        ),
    ),
) -> StreamingResponse:
    """Stream a lake Hermes memory dump (JSONL preferred for multi-table).

    **Ownership:** AI. **Auth:** API key required.

    **When to use:** Clone/backup the memory plane. Pair with ``/state/export``,
    ``/skills/download``, ``/config/soul`` for a full Hermes clone; park a
    finished archive on ``POST /backup``. Not OLAP ``/run/offload``.

    **Query:** ``format=jsonl|csv``, optional ``tables`` CSV of aliases.

    **Success:** streamed attachment (``memory-export.jsonl`` or ``.csv``).
    JSONL lines: ``{"table":"<alias>","row":{...}}``. CSV is facts/events only.
    **Errors:** 401; 400 bad format/table; store errors may abort the stream.
    """
    try:
        chosen = parse_tables_param(tables)
        chosen, fmt = validate_export_request(chosen, export_format)
    except (UnknownExportTableError, ExportFormatError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    media_type = "application/x-ndjson" if fmt == "jsonl" else "text/csv"
    extension = "jsonl" if fmt == "jsonl" else "csv"
    filename = f"memory-export.{extension}"

    return StreamingResponse(
        iter_memory_export(chosen, fmt),
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

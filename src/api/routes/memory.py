import asyncio
from typing import Any, Literal, Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator

from src.ai.memory.errors import (
    ExportFormatError,
    MemoryStoreError,
    UnknownExportTableError,
    UnknownSourceError,
    UnknownTaxonomyError,
)
from src.ai.memory.export import iter_memory_export, parse_tables_param, validate_export_request
from src.ai.memory.ingest import ingest_memories
from src.ai.memory.search import search_memories
from src.ai.memory.sources import DEFAULT_SEARCH_SOURCES
from src.api.routes.memory_explore import router as explore_router

router = APIRouter()


class MemorySearchHit(BaseModel):
    id: str
    source: str = Field(description="Embedding source bucket that produced the hit")
    content: Optional[str] = None
    category: Optional[str] = None
    taxonomy: Optional[str] = None
    ontology_concepts: list[str] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)
    score: float = Field(description="Cosine similarity score (higher is closer)")


class MemorySearchResponse(BaseModel):
    status: str = "success"
    query: str
    grounding: list[dict] = Field(default_factory=list)
    results: list[MemorySearchHit]


class MemoryIngestItem(BaseModel):
    content: str = Field(..., min_length=1, description="Memory text body")
    title: str = Field(
        ..., min_length=1, max_length=1024, description="Required short title"
    )
    category: Optional[str] = Field(
        default=None,
        max_length=255,
        description="Optional free-form agent label",
    )
    taxonomy: Literal["episodic", "semantic", "procedural", "sensory"] = Field(
        ...,
        description=(
            "Required CoALA cognitive type: episodic, semantic, "
            "procedural, or sensory"
        ),
    )

    @field_validator("category", mode="before")
    @classmethod
    def _normalize_category(cls, value: Any) -> Any:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @field_validator("taxonomy", mode="before")
    @classmethod
    def _normalize_taxonomy(cls, value: Any) -> Any:
        if value is None:
            return value
        return str(value).strip().lower()

    id: Optional[UUID] = Field(
        default=None,
        description="Optional UUID for upsert; generated when omitted",
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Arbitrary JSON metadata stored with the item"
    )
    ontology_concepts: list[str] = Field(
        default_factory=list,
        description="Optional ontology concept tags; unknown tags are kept",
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
        description="Must be true; every stored memory writes a 768-d embedding",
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
    """Upsert agent memories into the pgvector memories table and embed them.

    **Ownership:** AI (dedicated memories Postgres). **Auth:** API key.

    **When to use:** Write new or updated memory items for later
    ``GET /memory/search``. There is no separate embed/distill/episodic route.
    Every stored row includes a 768-d embedding. For a durable dump use
    ``GET /memory/export``.

    **Body:** ``ingested_by``, ``ingested_by_name``, ``items[]``. Each item
    requires ``title`` and ``content``. Item ``id`` is an optional UUID.
    Item ``category`` is optional free-form. Item ``taxonomy`` is required
    and must be ``episodic``, ``semantic``, ``procedural``, or ``sensory``.
    Item ``ontology_concepts`` is an optional list of concept tags.

    **Success:** ``{status, detail, ingested, embedded, duration_seconds?}``.
    **Errors:** 401; 400 embed disabled; 422 unknown / missing taxonomy or title;
    503 memory store / lake unavailable.
    """
    try:
        payload = await asyncio.to_thread(
            ingest_memories,
            [item.model_dump() for item in body.items],
            body.embed,
            ingested_by=body.ingested_by,
            ingested_by_name=body.ingested_by_name,
        )
    except UnknownTaxonomyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except MemoryStoreError as exc:
        detail = str(exc)
        status = (
            400
            if detail in {"embedding is required", "id must be a UUID"}
            or detail.startswith("ontology")
            or detail.startswith("at most")
            else 503
        )
        raise HTTPException(status_code=status, detail=detail) from exc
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
    category: str | None = Query(
        default=None,
        description="Optional free-form category filter",
    ),
    taxonomy: str | None = Query(
        default=None,
        description=(
            "Optional CoALA taxonomy filter: episodic, semantic, "
            "procedural, or sensory"
        ),
    ),
    concept: str | None = Query(
        default=None,
        description="Optional ontology concept tag filter",
    ),
) -> MemorySearchResponse:
    """Cosine similarity search over Hermes memory embeddings (pgvector).

    **Ownership:** AI. **Auth:** API key required.

    **When to use:** Retrieve relevant memories for an agent turn. Ingest first
    ``POST /memory/ingest``. Not DuckDB lake SQL (``POST /lake/query``) and not
    skill search (``GET /skills/search``).

    **Query:** ``query`` (required), optional repeated ``sources``, ``limit``,
    optional free-form ``category``, optional ``taxonomy``
    (``episodic`` | ``semantic`` | ``procedural`` | ``sensory``),
    optional ``concept`` tag filter.

    **Success:** ``{status, query, grounding, results[{id, source, content?, category?, taxonomy?, ontology_concepts, metadata, score}]}``.
    **Errors:** 401; 400 unknown source/taxonomy; 503 store unavailable.
    """
    chosen = list(DEFAULT_SEARCH_SOURCES) if sources is None else sources
    try:
        payload = await asyncio.to_thread(
            search_memories,
            query,
            chosen,
            limit,
            category,
            taxonomy,
            concept,
        )
    except (UnknownSourceError, UnknownTaxonomyError) as exc:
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
        description="Export encoding: jsonl (default) or csv.",
    ),
    tables: str | None = Query(
        default=None,
        description=(
            "Comma-separated aliases: memories. "
            "staging and embeddings are accepted as memories. Default: memories."
        ),
    ),
) -> StreamingResponse:
    """Stream a Hermes memory dump from the single pgvector memories table.

    **Ownership:** AI. **Auth:** API key required.

    **When to use:** Clone/backup the memory plane. Pair with ``/state/export``,
    ``/skills/download``, ``/config/soul`` for a full Hermes clone; park a
    finished archive on ``POST /backup``. Not OLAP ``/run/offload``.

    **Query:** ``format=jsonl|csv``, optional ``tables`` CSV of aliases.

    **Success:** streamed attachment (``memory-export.jsonl`` or ``.csv``).
    JSONL lines: ``{"table":"memories","row":{...}}``. CSV flattens the same rows.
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


router.include_router(explore_router)

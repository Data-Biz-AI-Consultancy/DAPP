from fastapi import APIRouter, Body

from src.api.pipeline_runner import INGEST_SOURCES, run_ingest, run_offload, run_transform
from src.api.schemas import (
    IngestRequest,
    IngestSourceInfo,
    IngestSourcesResponse,
    OffloadRequest,
    OffloadResponse,
    PipelineRunResponse,
)

router = APIRouter()


@router.get(
    "/ingest/sources",
    response_model=IngestSourcesResponse,
    summary="List MotherDuck ingest sources",
)
async def list_ingest_sources() -> IngestSourcesResponse:
    """Catalog of allowed ``source`` ids for ``POST /run/ingest``.

    **Ownership:** OLAP (MotherDuck). **Auth:** API key required.

    **When to use:** Before ingest — discover valid ``source`` values and short
    descriptions. Prefer this over guessing source ids.

    **Success:** ``{sources: [{source, description, dataset?}]}``.
    **Errors:** 401 missing/invalid key.
    """
    sources = [
        IngestSourceInfo(
            source=source_id,
            description=meta["description"],
            dataset=meta.get("dataset"),
        )
        for source_id, meta in sorted(INGEST_SOURCES.items())
    ]
    return IngestSourcesResponse(sources=sources)


@router.post(
    "/ingest",
    response_model=PipelineRunResponse,
    summary="Run one MotherDuck ingest",
)
async def ingest(body: IngestRequest) -> PipelineRunResponse:
    """Run a single dlt ingest into MotherDuck, selected by ``source``.

    **Ownership:** OLAP (MotherDuck). **Auth:** API key required.

    **When to use:** Sync one analytics/CRM source into MD. Call
    ``GET /run/ingest/sources`` first. For warehouse reshaping after ingest use
    ``POST /run/transform``. To copy MD tables onto the lake use
    ``POST /run/offload`` (not this route).

    **Body:** ``source`` (required), optional ``table`` scope, optional
    ``options`` map (per-source knobs).

    **Success:** ``PipelineRunResponse`` (status, pipeline, duration, stdout/stderr).
    **Errors:** 401; 400 unknown/invalid source; pipeline failures surface in
    response status/stderr (not a separate Hermes plane).
    """
    payload = run_ingest(
        body.source,
        table=body.table,
        options=body.options or None,
    )
    return PipelineRunResponse(**payload)


@router.post(
    "/offload",
    response_model=OffloadResponse,
    summary="Offload MotherDuck tables to the private lake",
)
async def offload(
    body: OffloadRequest = Body(default_factory=OffloadRequest),
) -> OffloadResponse:
    """Copy MotherDuck tables to lake ``raw/olap-offload/{ts}/``.

    **Ownership:** OLAP → lake landing (analytics artifacts). **Auth:** API key.

    **When to use:** Park MD mart/tables on the private lake for archival or
    downstream lake SQL. Not Hermes park-upload (``POST /backup``), not
    ops-Postgres reverse ETL, and not generic ``PUT /lake/objects``.

    **Body:** optional ``tables`` (empty → default ``t_jager`` mart set);
    ``format`` ``parquet`` (default) or ``jsonl``.

    **Success:** ``OffloadResponse`` with ``prefix``, ``objects``, ``manifest_key``.
    **Errors:** 401; 503 when ``LAKE_S3_*`` is not configured.
    """
    payload = run_offload(tables=body.tables or None, fmt=body.format)
    return OffloadResponse(**payload)


@router.post(
    "/transform",
    response_model=PipelineRunResponse,
    summary="Run OLAP data transformation",
)
async def transform() -> PipelineRunResponse:
    """Run OLAP transforms (dbt-style) against MotherDuck.

    **Ownership:** OLAP (MotherDuck). **Auth:** API key required.

    **When to use:** After ingest when models/marts need rebuilding. Does not
    write Hermes planes or land objects under ``raw/`` — use ``/run/offload``
    for MD→lake copies.

    **Success:** ``PipelineRunResponse``. **Errors:** 401; transform failures
    appear in status/stdout/stderr.
    """
    return PipelineRunResponse(**run_transform())

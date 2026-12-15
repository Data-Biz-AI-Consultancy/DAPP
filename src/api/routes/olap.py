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
    """Catalog of allowed ``source`` values for ``POST /run/ingest``."""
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
    """Run a single MotherDuck ingest selected by ``source``."""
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
    """MotherDuck → private lake (``raw/olap-offload/{ts}/``).

    Not Hermes park-upload (``POST /backup``) and not ops-Postgres reverse
    ETL. Requires ``LAKE_S3_*`` (503 when lake is not configured).
    """
    payload = run_offload(tables=body.tables or None, fmt=body.format)
    return OffloadResponse(**payload)


@router.post(
    "/transform",
    response_model=PipelineRunResponse,
    summary="Run OLAP data transformation",
)
async def transform() -> PipelineRunResponse:
    """Run OLAP data transformation against MotherDuck."""
    return PipelineRunResponse(**run_transform())

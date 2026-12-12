from fastapi import APIRouter

from src.api.pipeline_runner import INGEST_SOURCES, run_export, run_ingest, run_transform
from src.api.schemas import (
    IngestRequest,
    IngestSourceInfo,
    IngestSourcesResponse,
    PipelineRunResponse,
)

router = APIRouter()


@router.get(
    "/ingest/sources",
    response_model=IngestSourcesResponse,
    tags=["Data Ingestion"],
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
    tags=["Data Ingestion"],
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
    "/export",
    response_model=PipelineRunResponse,
    tags=["export"],
    summary="Export analytics back to ops Postgres",
)
async def export() -> PipelineRunResponse:
    """MotherDuck → ops Postgres reverse ETL."""
    return PipelineRunResponse(**run_export())


@router.post(
    "/transform",
    response_model=PipelineRunResponse,
    tags=["Data Transformation"],
    summary="Run OLAP data transformation",
)
async def transform() -> PipelineRunResponse:
    """Run OLAP data transformation against MotherDuck."""
    return PipelineRunResponse(**run_transform())

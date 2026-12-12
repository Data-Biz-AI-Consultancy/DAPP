"""Shared API response models."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class PipelineRunResponse(BaseModel):
    status: str
    pipeline: str
    duration_seconds: float
    stdout: str = ""
    stderr: str = ""


class IngestRequest(BaseModel):
    source: str = Field(..., description="Ingest source id from GET /run/ingest/sources")
    table: Optional[str] = Field(
        default=None,
        description="Optional table/resource scope (passed as DAPP_INGEST_TABLE)",
    )
    options: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional per-source knobs (passed as DAPP_INGEST_OPTIONS JSON)",
    )


class IngestSourceInfo(BaseModel):
    source: str
    description: str
    dataset: Optional[str] = None


class IngestSourcesResponse(BaseModel):
    sources: list[IngestSourceInfo]

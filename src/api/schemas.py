"""Shared API response models."""

from typing import Any, Literal, Optional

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


class OffloadRequest(BaseModel):
    tables: list[str] = Field(
        default_factory=list,
        description=(
            "MotherDuck tables to offload (schema.table or bare name under t_jager). "
            "Empty → default t_jager mart set."
        ),
    )
    format: Literal["parquet", "jsonl"] = Field(
        default="parquet",
        description="Artifact encoding under raw/olap-offload/{ts}/",
    )


class OffloadObjectInfo(BaseModel):
    table: str
    key: str
    rows: int
    bytes: int
    format: str


class OffloadResponse(BaseModel):
    status: str
    pipeline: str = "offload"
    duration_seconds: float
    prefix: str
    format: str
    objects: list[OffloadObjectInfo]
    manifest_key: str = ""

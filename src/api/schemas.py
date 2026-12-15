"""Shared API response models."""

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class PipelineRunResponse(BaseModel):
    status: str = Field(description="Pipeline outcome, e.g. success or error")
    pipeline: str = Field(description="Pipeline id, e.g. ingest or transform")
    duration_seconds: float = Field(description="Wall-clock runtime in seconds")
    stdout: str = Field(default="", description="Captured pipeline stdout")
    stderr: str = Field(default="", description="Captured pipeline stderr")


class IngestRequest(BaseModel):
    source: str = Field(
        ...,
        description="Ingest source id from GET /run/ingest/sources (required)",
    )
    table: Optional[str] = Field(
        default=None,
        description="Optional table/resource scope (passed as DAPP_INGEST_TABLE)",
    )
    options: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional per-source knobs (passed as DAPP_INGEST_OPTIONS JSON)",
    )


class IngestSourceInfo(BaseModel):
    source: str = Field(description="Id to pass as IngestRequest.source")
    description: str = Field(description="Human-readable source summary")
    dataset: Optional[str] = Field(
        default=None, description="Optional MotherDuck/dataset hint"
    )


class IngestSourcesResponse(BaseModel):
    sources: list[IngestSourceInfo] = Field(
        description="Catalog of allowed MotherDuck ingest sources"
    )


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
    table: str = Field(description="Source MotherDuck table name")
    key: str = Field(description="Lake object key under the offload prefix")
    rows: int = Field(description="Rows written")
    bytes: int = Field(description="Bytes written")
    format: str = Field(description="parquet or jsonl")


class OffloadResponse(BaseModel):
    status: str = Field(description="Pipeline outcome")
    pipeline: str = Field(default="offload", description="Always offload")
    duration_seconds: float
    prefix: str = Field(description="Lake prefix raw/olap-offload/{ts}/")
    format: str = Field(description="Artifact encoding used")
    objects: list[OffloadObjectInfo] = Field(description="Per-table lake objects written")
    manifest_key: str = Field(
        default="", description="Lake key of the offload manifest when present"
    )

"""Authenticated /lake routes — private data lake (backups, landing, query)."""

from __future__ import annotations

import asyncio
import base64
import json
from typing import Any, Literal, Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from src.lake import errors as lake_errors
from src.lake import service as lake_service
from src.utils import lake_s3

router = APIRouter()


class LakeHealthResponse(BaseModel):
    status: str
    s3_configured: bool
    bucket: Optional[str] = None
    endpoint_set: bool = False
    lakekeeper_configured: bool = False
    query_available: bool = False


class BackupUploadResponse(BaseModel):
    status: str
    instance_id: str
    kind: str
    timestamp: str
    prefix: str
    archive_key: str
    manifest_key: str
    bytes: int


class BackupListItem(BaseModel):
    instance_id: str
    timestamp: str
    prefix: str
    kind: Optional[str] = None
    objects: list[str] = Field(default_factory=list)
    bytes: int = 0


class BackupListResponse(BaseModel):
    backups: list[BackupListItem]


class ObjectPutJsonRequest(BaseModel):
    key: str = Field(..., min_length=1, max_length=512)
    content_base64: Optional[str] = None
    content_text: Optional[str] = None
    content_type: Optional[str] = Field(default="application/octet-stream")


class ObjectPutResponse(BaseModel):
    status: str
    key: str
    s3_key: str
    bytes: int
    etag: Optional[str] = None
    content_type: str


class ObjectListItem(BaseModel):
    key: str
    s3_key: str
    bytes: Optional[int] = None
    etag: Optional[str] = None
    last_modified: Optional[str] = None


class ObjectListResponse(BaseModel):
    objects: list[ObjectListItem]


class LakeQueryRequest(BaseModel):
    sql: str = Field(..., min_length=1, max_length=20_000)
    max_rows: int = Field(default=500, ge=1, le=5000)


def _map_errors(exc: Exception) -> HTTPException:
    if isinstance(exc, lake_errors.LakeValidationError):
        return HTTPException(status_code=400, detail=str(exc))
    if isinstance(
        exc, (lake_errors.LakeObjectMissingError, lake_s3.LakeObjectNotFoundError)
    ):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, lake_errors.LakeQueryUnavailableError):
        return HTTPException(status_code=501, detail=str(exc))
    if isinstance(
        exc, (lake_errors.LakeNotConfiguredError, lake_s3.LakeNotConfiguredError)
    ):
        return HTTPException(status_code=503, detail=str(exc))
    raise exc


_LAKE_EXC = (
    lake_errors.LakeValidationError,
    lake_errors.LakeObjectMissingError,
    lake_errors.LakeQueryUnavailableError,
    lake_errors.LakeNotConfiguredError,
    lake_s3.LakeNotConfiguredError,
    lake_s3.LakeObjectNotFoundError,
)


@router.get("/health", response_model=LakeHealthResponse)
async def get_lake_health() -> LakeHealthResponse:
    """Lake configuration probe (still requires API key via router deps)."""
    return LakeHealthResponse(**lake_service.lake_health())


@router.post("/backups", response_model=BackupUploadResponse)
async def post_backup(
    instance_id: str = Form(...),
    kind: Literal["hermes", "vectordb", "dapp"] = Form("hermes"),
    archive: UploadFile = File(...),
    manifest: Optional[str] = Form(
        default=None,
        description="Optional JSON object string merged into stored manifest.json",
    ),
) -> BackupUploadResponse:
    """Upload backup archive + manifest under hermes/{id}/backups/{ts}/."""
    raw = await archive.read()
    manifest_obj: Optional[dict[str, Any]] = None
    if manifest and manifest.strip():
        try:
            parsed = json.loads(manifest)
        except json.JSONDecodeError as exc:
            raise HTTPException(
                status_code=400, detail="manifest must be valid JSON"
            ) from exc
        if not isinstance(parsed, dict):
            raise HTTPException(status_code=400, detail="manifest must be a JSON object")
        manifest_obj = parsed

    try:
        result = await asyncio.to_thread(
            lake_service.upload_backup,
            instance_id=instance_id,
            archive=raw,
            kind=kind,
            archive_filename=archive.filename,
            manifest=manifest_obj,
        )
    except _LAKE_EXC as exc:
        raise _map_errors(exc) from exc
    return BackupUploadResponse(**result)


@router.get("/backups", response_model=BackupListResponse)
async def get_backups(
    instance_id: Optional[str] = Query(default=None),
    kind: Optional[Literal["hermes", "vectordb", "dapp"]] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
) -> BackupListResponse:
    """List Hermes backups and/or VectorDB dumps (optionally filter instance/kind)."""
    try:
        items = await asyncio.to_thread(
            lake_service.list_backups,
            instance_id=instance_id,
            kind=kind,
            limit=limit,
        )
    except _LAKE_EXC as exc:
        raise _map_errors(exc) from exc
    return BackupListResponse(backups=[BackupListItem(**item) for item in items])


async def _put_object_multipart(
    key: str,
    file: UploadFile,
    content_type: Optional[str],
) -> ObjectPutResponse:
    body = await file.read()
    try:
        result = await asyncio.to_thread(
            lake_service.put_raw_object,
            key=key,
            body=body,
            content_type=content_type or file.content_type or "application/octet-stream",
        )
    except _LAKE_EXC as exc:
        raise _map_errors(exc) from exc
    return ObjectPutResponse(**result)


@router.post("/objects", response_model=ObjectPutResponse)
async def post_object_multipart(
    key: str = Form(...),
    file: UploadFile = File(...),
    content_type: Optional[str] = Form(default=None),
) -> ObjectPutResponse:
    """Put a landing-zone object under raw/{key} (multipart)."""
    return await _put_object_multipart(key, file, content_type)


@router.put("/objects", response_model=ObjectPutResponse)
async def put_object_multipart(
    key: str = Form(...),
    file: UploadFile = File(...),
    content_type: Optional[str] = Form(default=None),
) -> ObjectPutResponse:
    """Put a landing-zone object under raw/{key} (multipart PUT)."""
    return await _put_object_multipart(key, file, content_type)


@router.post("/objects/json", response_model=ObjectPutResponse)
async def put_object_json(body: ObjectPutJsonRequest) -> ObjectPutResponse:
    """Put a landing-zone object via JSON text or base64 (small payloads)."""
    if body.content_base64 is not None:
        try:
            raw = base64.b64decode(body.content_base64, validate=True)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=400, detail="content_base64 is invalid"
            ) from exc
    elif body.content_text is not None:
        raw = body.content_text.encode("utf-8")
    else:
        raise HTTPException(
            status_code=400, detail="Provide content_text or content_base64"
        )
    try:
        result = await asyncio.to_thread(
            lake_service.put_raw_object,
            key=body.key,
            body=raw,
            content_type=body.content_type or "application/octet-stream",
        )
    except _LAKE_EXC as exc:
        raise _map_errors(exc) from exc
    return ObjectPutResponse(**result)


@router.get("/objects", response_model=ObjectListResponse)
async def list_objects(
    prefix: str = Query(default=""),
    limit: int = Query(default=100, ge=1, le=1000),
) -> ObjectListResponse:
    """List landing-zone objects under raw/ (optional prefix)."""
    try:
        items = await asyncio.to_thread(
            lake_service.list_raw_objects,
            prefix=prefix,
            limit=limit,
        )
    except _LAKE_EXC as exc:
        raise _map_errors(exc) from exc
    return ObjectListResponse(objects=[ObjectListItem(**item) for item in items])


@router.get("/objects/{key:path}")
async def get_object(key: str) -> Response:
    """Download a landing-zone object by relative key under raw/."""
    try:
        raw, meta = await asyncio.to_thread(lake_service.get_raw_object, key)
    except _LAKE_EXC as exc:
        raise _map_errors(exc) from exc
    headers: dict[str, str] = {}
    if meta.get("etag"):
        headers["ETag"] = str(meta["etag"])
    filename = key.rsplit("/", 1)[-1]
    headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    return Response(
        content=raw,
        media_type=meta.get("content_type") or "application/octet-stream",
        headers=headers,
    )


@router.get("/query")
async def get_query_health() -> dict[str, Any]:
    """Query-path readiness."""
    health = lake_service.lake_health()
    if not health["s3_configured"]:
        raise HTTPException(
            status_code=503,
            detail="Private lake S3 is not configured; cannot run /lake/query",
        )
    return {
        "status": "ready",
        "query_available": True,
        "engine": "duckdb",
        "lakekeeper_configured": health["lakekeeper_configured"],
    }


@router.post("/query")
async def post_query(body: LakeQueryRequest) -> dict[str, Any]:
    """Run read-only SQL via DuckDB against lake S3 (Iceberg optional)."""
    try:
        return await asyncio.to_thread(
            lake_service.run_lake_query,
            body.sql,
            max_rows=body.max_rows,
        )
    except _LAKE_EXC as exc:
        raise _map_errors(exc) from exc

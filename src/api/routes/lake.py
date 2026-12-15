"""Authenticated /lake routes — private data lake objects and query."""

from __future__ import annotations

import asyncio
import base64
from typing import Any, Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from src.lake import errors as lake_errors
from src.lake import service as lake_service
from src.utils import lake_s3

router = APIRouter()


class LakeHealthResponse(BaseModel):
    status: str = Field(description="ok when settings load; otherwise error-ish status")
    s3_configured: bool = Field(description="True when LAKE_S3_* credentials/bucket are set")
    bucket: Optional[str] = Field(default=None, description="Configured lake bucket name")
    endpoint_set: bool = Field(
        default=False, description="True when LAKE_S3_ENDPOINT is set (SeaweedFS/R2/S3)"
    )
    lakekeeper_configured: bool = Field(
        default=False, description="True when Lakekeeper/Iceberg catalog env is present"
    )
    query_available: bool = Field(
        default=False, description="True when DuckDB lake query path is usable"
    )


class ObjectPutJsonRequest(BaseModel):
    key: str = Field(
        ...,
        min_length=1,
        max_length=512,
        description="Relative key under landing zone raw/ (no leading raw/)",
    )
    content_base64: Optional[str] = Field(
        default=None,
        description="Base64-encoded bytes (mutually exclusive with content_text)",
    )
    content_text: Optional[str] = Field(
        default=None,
        description="UTF-8 text body (mutually exclusive with content_base64)",
    )
    content_type: Optional[str] = Field(
        default="application/octet-stream",
        description="Stored Content-Type / MIME",
    )


class ObjectPutResponse(BaseModel):
    status: str
    key: str = Field(description="Relative key under raw/")
    s3_key: str = Field(description="Full S3 object key including raw/ prefix")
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
    sql: str = Field(
        ...,
        min_length=1,
        max_length=20_000,
        description="Read-only SQL executed via DuckDB against lake S3",
    )
    max_rows: int = Field(
        default=500,
        ge=1,
        le=5000,
        description="Row cap for the result set",
    )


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


@router.get(
    "/health",
    response_model=LakeHealthResponse,
    summary="Lake configuration health",
)
async def get_lake_health() -> LakeHealthResponse:
    """Report whether lake S3 settings and query path look configured.

    **Ownership:** Lake. **Auth:** API key required (unlike public ``/readyz``).

    **When to use:** Debug lake connectivity after ``/readyz`` passes, or when
    object/query calls return 503. Not a substitute for Hermes AI plane checks.

    **Success:** ``LakeHealthResponse`` flags. **Errors:** 401.
    """
    return LakeHealthResponse(**lake_service.lake_health())


@router.put(
    "/objects",
    response_model=ObjectPutResponse,
    summary="Upload lake landing object (multipart)",
)
async def put_object_multipart(
    key: str = Form(..., description="Relative key under raw/"),
    file: UploadFile = File(..., description="Binary payload"),
    content_type: Optional[str] = Form(
        default=None, description="Optional MIME; defaults to upload Content-Type"
    ),
) -> ObjectPutResponse:
    """Put a landing-zone object under ``raw/{key}`` via multipart form.

    **Ownership:** Lake (landing ``raw/``). **Auth:** API key required.

    **When to use:** Large or binary uploads into the landing zone. For small
    JSON/text prefer ``POST /lake/objects/json``. Not for Hermes memories,
    skills, state, soul, or park archives (use **AI** routes / ``/backup``).

    **Success:** ``ObjectPutResponse``. **Errors:** 401; 400 invalid key;
    503 lake not configured.
    """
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


@router.post(
    "/objects/json",
    response_model=ObjectPutResponse,
    summary="Upload lake landing object (JSON body)",
)
async def put_object_json(body: ObjectPutJsonRequest) -> ObjectPutResponse:
    """Put a landing-zone object via JSON ``content_text`` or ``content_base64``.

    **Ownership:** Lake. **Auth:** API key required.

    **When to use:** Small payloads from agents/n8n without multipart. Provide
    exactly one of ``content_text`` or ``content_base64``. For large files use
    ``PUT /lake/objects``.

    **Success:** ``ObjectPutResponse``. **Errors:** 401; 400 missing/invalid
    content; 503 lake not configured.
    """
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


@router.get(
    "/objects",
    response_model=ObjectListResponse,
    summary="List lake landing objects",
)
async def list_objects(
    prefix: str = Query(
        default="",
        description="Optional key prefix under raw/ (no leading raw/)",
    ),
    limit: int = Query(default=100, ge=1, le=1000, description="Max objects to return"),
) -> ObjectListResponse:
    """List landing-zone objects under ``raw/`` (optional prefix).

    **Ownership:** Lake. **Auth:** API key required.

    **When to use:** Discover keys before ``GET /lake/objects/{key}``. Does not
    list Hermes ``hermes/{instance}/…`` trees (use AI export/list routes).

    **Success:** ``{objects: [...]}``. **Errors:** 401; 503 lake not configured.
    """
    try:
        items = await asyncio.to_thread(
            lake_service.list_raw_objects,
            prefix=prefix,
            limit=limit,
        )
    except _LAKE_EXC as exc:
        raise _map_errors(exc) from exc
    return ObjectListResponse(objects=[ObjectListItem(**item) for item in items])


@router.get(
    "/objects/{key:path}",
    summary="Download lake landing object",
)
async def get_object(key: str) -> Response:
    """Download a landing-zone object by relative key under ``raw/``.

    **Ownership:** Lake. **Auth:** API key required.

    **When to use:** Fetch a previously uploaded ``raw/`` object. Path param
    ``key`` is relative (no ``raw/`` prefix). Not for Hermes plane files.

    **Success:** binary body with Content-Type / Content-Disposition.
    **Errors:** 401; 404 missing object; 503 lake not configured.
    """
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


@router.post(
    "/query",
    summary="Run read-only DuckDB SQL on the lake",
)
async def post_query(body: LakeQueryRequest) -> dict[str, Any]:
    """Execute read-only SQL via DuckDB against lake S3 (Iceberg optional).

    **Ownership:** Lake. **Auth:** API key required.

    **When to use:** Ad-hoc analytics over lake objects/warehouse. Not for
    Hermes memory cosine search (``GET /memory/search``) or MotherDuck jobs
    (``/run/*``).

    **Body:** ``sql``, optional ``max_rows`` (default 500, max 5000).

    **Success:** result dict (columns/rows; shape from lake service).
    **Errors:** 401; 400 bad SQL/validation; 501 query unavailable; 503 lake
    not configured.
    """
    try:
        return await asyncio.to_thread(
            lake_service.run_lake_query,
            body.sql,
            max_rows=body.max_rows,
        )
    except _LAKE_EXC as exc:
        raise _map_errors(exc) from exc

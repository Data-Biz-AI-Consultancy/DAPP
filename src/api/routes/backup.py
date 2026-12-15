"""Authenticated /backup routes — park-only Hermes archive upload + list."""

from __future__ import annotations

import asyncio
import json
from typing import Any, Literal, Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from src.lake import errors as lake_errors
from src.lake import service as lake_service
from src.utils import lake_s3

router = APIRouter()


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


@router.post("", response_model=BackupUploadResponse)
async def post_backup(
    instance_id: str = Form(...),
    kind: Literal["hermes", "vectordb"] = Form("hermes"),
    archive: UploadFile = File(...),
    manifest: Optional[str] = Form(
        default=None,
        description="Optional JSON object string merged into stored manifest.json",
    ),
) -> BackupUploadResponse:
    """Upload external park-only archive under hermes/{id}/backups|memories/{ts}/.

    ``kind=dapp`` is rejected — clone via per-plane AI exports
    (``/memory/export``, ``/state/export``, ``/skills/download``, ``/config/soul``).
    """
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


@router.get("", response_model=BackupListResponse)
async def get_backups(
    instance_id: Optional[str] = Query(default=None),
    kind: Optional[Literal["hermes", "vectordb"]] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
) -> BackupListResponse:
    """List external park-only uploads (``hermes`` or legacy ``vectordb`` kind)."""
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

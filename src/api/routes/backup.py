"""Authenticated /backup routes — assemble and upload a DAPP export archive."""

from __future__ import annotations

import asyncio
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.ai.backup.create import create_backup
from src.ai.backup.errors import (
    BackupNotConfiguredError,
    BackupStoreError,
    BackupValidationError,
)
from src.ai.config.errors import ConfigValidationError

router = APIRouter()


class BackupCreateResponse(BaseModel):
    status: str = "stored"
    instance_id: str
    kind: str
    timestamp: str
    prefix: str
    archive_key: str
    manifest_key: str
    bytes: int
    checksums: dict[str, str] = Field(default_factory=dict)


def _map_errors(exc: Exception) -> HTTPException:
    if isinstance(exc, (BackupValidationError, ConfigValidationError)):
        return HTTPException(status_code=400, detail=str(exc))
    if isinstance(exc, BackupNotConfiguredError):
        return HTTPException(status_code=503, detail=str(exc))
    if isinstance(exc, BackupStoreError):
        return HTTPException(status_code=503, detail=str(exc))
    raise exc


@router.post("/create", response_model=BackupCreateResponse)
async def backup_create(
    instance_id: Optional[str] = Query(
        None,
        description="Hermes instance id (default: HERMES_INSTANCE_ID or 'default').",
    ),
) -> BackupCreateResponse:
    """Assemble soul + memory + state + skills and upload ``kind=dapp`` to the lake.

    Server-side restore (``POST /backup/restore``) is **out of scope** — clients
    clone from the exported archive / lake objects.
    """
    try:
        result: dict[str, Any] = await asyncio.to_thread(
            create_backup, instance_id=instance_id
        )
    except (
        BackupValidationError,
        BackupNotConfiguredError,
        BackupStoreError,
        ConfigValidationError,
    ) as exc:
        raise _map_errors(exc) from exc
    return BackupCreateResponse(**result)

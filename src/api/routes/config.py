"""Authenticated /config routes — durable agent soul / system-prompt store."""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.ai.config.errors import (
    ConfigNotFoundError,
    ConfigStoreError,
    ConfigValidationError,
)
from src.ai.config.factory import get_soul_store

router = APIRouter()


class SoulPutRequest(BaseModel):
    system_prompt: str = Field(..., min_length=1)
    persona: Optional[dict[str, Any]] = None
    routing: Optional[dict[str, Any]] = None
    metadata: Optional[dict[str, Any]] = None


class SoulResponse(BaseModel):
    instance_id: str
    payload: dict[str, Any]
    updated_at: datetime


def _store():
    return get_soul_store()


def _map_errors(exc: Exception) -> HTTPException:
    if isinstance(exc, ConfigNotFoundError):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, ConfigValidationError):
        return HTTPException(status_code=400, detail=str(exc))
    if isinstance(exc, ConfigStoreError):
        return HTTPException(status_code=503, detail=str(exc))
    raise exc


def _serialize(entry: dict[str, Any]) -> SoulResponse:
    return SoulResponse(
        instance_id=entry["instance_id"],
        payload=entry["payload"],
        updated_at=entry["updated_at"],
    )


@router.get("/soul", response_model=SoulResponse)
async def get_soul(
    instance_id: Optional[str] = Query(
        None,
        description="Hermes instance id (default: HERMES_INSTANCE_ID or 'default').",
    ),
) -> SoulResponse:
    """Fetch soul for an instance; 404 if unset."""
    try:
        entry = await asyncio.to_thread(_store().get, instance_id)
    except (ConfigValidationError, ConfigNotFoundError, ConfigStoreError) as exc:
        raise _map_errors(exc) from exc
    return _serialize(entry)


@router.put("/soul", response_model=SoulResponse)
async def put_soul(
    body: SoulPutRequest,
    instance_id: Optional[str] = Query(
        None,
        description="Hermes instance id (default: HERMES_INSTANCE_ID or 'default').",
    ),
) -> SoulResponse:
    """Upsert soul payload for an instance."""
    payload = body.model_dump(exclude_none=True)
    try:
        entry = await asyncio.to_thread(_store().put, payload, instance_id)
    except (ConfigValidationError, ConfigNotFoundError, ConfigStoreError) as exc:
        raise _map_errors(exc) from exc
    return _serialize(entry)

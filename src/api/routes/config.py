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
    system_prompt: str = Field(
        ...,
        min_length=1,
        description="Primary system prompt / soul text for the Hermes instance",
    )
    persona: Optional[dict[str, Any]] = Field(
        default=None, description="Optional persona JSON blob"
    )
    routing: Optional[dict[str, Any]] = Field(
        default=None, description="Optional routing / tool-policy JSON blob"
    )
    metadata: Optional[dict[str, Any]] = Field(
        default=None, description="Optional free-form metadata"
    )


class SoulResponse(BaseModel):
    instance_id: str = Field(description="Hermes instance id the soul belongs to")
    payload: dict[str, Any] = Field(description="Stored soul fields (prompt, persona, …)")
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


@router.get(
    "/soul",
    response_model=SoulResponse,
    summary="Get Hermes soul / system prompt",
)
async def get_soul(
    instance_id: Optional[str] = Query(
        None,
        description="Hermes instance id (default: HERMES_INSTANCE_ID or 'default').",
    ),
) -> SoulResponse:
    """Fetch soul for an instance; 404 if unset.

    **Ownership:** AI (``hermes/{instance}/config/``). **Auth:** API key.

    **When to use:** Load the agent system prompt / persona before a run. Part
    of Hermes clone together with memory/state/skills exports. Not working
    memory KV (``/state/*``).

    **Success:** ``{instance_id, payload, updated_at}``.
    **Errors:** 401; 404 unset; 503 store unavailable.
    """
    try:
        entry = await asyncio.to_thread(_store().get, instance_id)
    except (ConfigValidationError, ConfigNotFoundError, ConfigStoreError) as exc:
        raise _map_errors(exc) from exc
    return _serialize(entry)


@router.put(
    "/soul",
    response_model=SoulResponse,
    summary="Upsert Hermes soul / system prompt",
)
async def put_soul(
    body: SoulPutRequest,
    instance_id: Optional[str] = Query(
        None,
        description="Hermes instance id (default: HERMES_INSTANCE_ID or 'default').",
    ),
) -> SoulResponse:
    """Upsert soul payload for an instance.

    **Ownership:** AI. **Auth:** API key required.

    **When to use:** Create or replace the durable system prompt / persona for
    a Hermes instance on the lake.

    **Body:** ``system_prompt`` (required), optional ``persona``, ``routing``,
    ``metadata``.

    **Success:** ``SoulResponse``. **Errors:** 401; 400 validation; 503.
    """
    payload = body.model_dump(exclude_none=True)
    try:
        entry = await asyncio.to_thread(_store().put, payload, instance_id)
    except (ConfigValidationError, ConfigNotFoundError, ConfigStoreError) as exc:
        raise _map_errors(exc) from exc
    return _serialize(entry)

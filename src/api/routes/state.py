"""Authenticated /state routes — durable agent working-memory KV."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime
from typing import Any, Literal, Optional, Union

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from src.ai.state.errors import (
    StateNotFoundError,
    StateStoreError,
    StateValidationError,
)
from src.ai.state.factory import get_agent_kv_store

router = APIRouter()


class StatePutRequest(BaseModel):
    value: Any
    ttl_seconds: Optional[int] = Field(default=None, gt=0)


class StateEntryResponse(BaseModel):
    namespace: str
    key: str
    value: Any
    updated_at: datetime
    expires_at: Optional[datetime] = None


class StateKeySummary(BaseModel):
    namespace: str
    key: str
    updated_at: datetime
    expires_at: Optional[datetime] = None
    value: Optional[Any] = None


class StateDeleteResponse(BaseModel):
    status: str = "deleted"
    namespace: str
    key: str
    deleted: bool


def _store():
    return get_agent_kv_store()


def _map_errors(exc: Exception) -> HTTPException:
    if isinstance(exc, StateNotFoundError):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, StateValidationError):
        return HTTPException(status_code=400, detail=str(exc))
    if isinstance(exc, StateStoreError):
        return HTTPException(status_code=503, detail=str(exc))
    raise exc


def _serialize_entry(entry: dict[str, Any]) -> StateEntryResponse:
    return StateEntryResponse(
        namespace=entry["namespace"],
        key=entry["key"],
        value=entry["value"],
        updated_at=entry["updated_at"],
        expires_at=entry.get("expires_at"),
    )


@router.put("/{namespace}/{key}", response_model=StateEntryResponse)
async def put_state(
    namespace: str, key: str, body: StatePutRequest
) -> StateEntryResponse:
    """Upsert a KV entry (optional TTL)."""
    try:
        entry = await asyncio.to_thread(
            _store().put, namespace, key, body.value, body.ttl_seconds
        )
    except (StateValidationError, StateNotFoundError, StateStoreError) as exc:
        raise _map_errors(exc) from exc
    return _serialize_entry(entry)


@router.get("/{namespace}/{key}", response_model=StateEntryResponse)
async def get_state(namespace: str, key: str) -> StateEntryResponse:
    """Fetch one key; 404 if missing or expired (lazy-deletes expired)."""
    try:
        entry = await asyncio.to_thread(_store().get, namespace, key)
    except (StateValidationError, StateNotFoundError, StateStoreError) as exc:
        raise _map_errors(exc) from exc
    return _serialize_entry(entry)


@router.delete("/{namespace}/{key}", response_model=StateDeleteResponse)
async def delete_state(namespace: str, key: str) -> StateDeleteResponse:
    """Delete one key (idempotent)."""
    try:
        result = await asyncio.to_thread(_store().delete, namespace, key)
    except (StateValidationError, StateNotFoundError, StateStoreError) as exc:
        raise _map_errors(exc) from exc
    return StateDeleteResponse(**result)


def _json_default(obj: Any) -> Any:
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


@router.get("/export", response_model=None)
async def export_state(
    namespace: Optional[str] = Query(
        None,
        description="Optional single-namespace filter (agent id = namespace).",
    ),
    export_format: Literal["json", "jsonl"] = Query(
        "json",
        alias="format",
        description="Response shape: JSON array (default) or newline-delimited JSON.",
    ),
) -> Union[list[StateEntryResponse], Response]:
    """Export non-expired KV entries (backup). Registered before /{namespace}."""
    try:
        items = await asyncio.to_thread(
            lambda: _store().export_all(namespace)
        )
    except (StateValidationError, StateNotFoundError, StateStoreError) as exc:
        raise _map_errors(exc) from exc
    entries = [_serialize_entry(item) for item in items]
    if export_format == "jsonl":
        lines = [
            json.dumps(
                entry.model_dump(mode="json"),
                ensure_ascii=False,
                default=_json_default,
            )
            for entry in entries
        ]
        body = "\n".join(lines)
        if body:
            body += "\n"
        return Response(content=body, media_type="application/x-ndjson")
    return entries


@router.get(
    "/{namespace}",
    response_model=list[StateKeySummary],
    response_model_exclude_none=True,
)
async def list_state(
    namespace: str,
    include_values: bool = Query(
        False, description="Include values in the listing (default off)."
    ),
) -> list[StateKeySummary]:
    """List keys in a namespace (+ updated_at); values optional."""
    try:
        items = await asyncio.to_thread(
            lambda: _store().list_keys(namespace, include_values=include_values)
        )
    except (StateValidationError, StateNotFoundError, StateStoreError) as exc:
        raise _map_errors(exc) from exc
    return [StateKeySummary(**item) for item in items]

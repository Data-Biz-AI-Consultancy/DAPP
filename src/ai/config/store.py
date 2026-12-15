"""Durable agent soul store — lake ``hermes/{id}/config/soul.json`` + in-memory tests."""

from __future__ import annotations

import json
import logging
import threading
from datetime import date, datetime, timezone
from typing import Any, Protocol

from src.ai.config.errors import (
    ConfigNotFoundError,
    ConfigStoreError,
    ConfigValidationError,
)
from src.ai.config.validation import validate_instance_id, validate_soul_payload
from src.ai.hermes_layout import soul_key
from src.lake.errors import LakeNotConfiguredError
from src.utils import lake_s3

logger = logging.getLogger("dapp.config.soul")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _json_default(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


class SoulStore(Protocol):
    def get(self, instance_id: str | None = None) -> dict[str, Any]: ...

    def put(
        self, payload: dict[str, Any], instance_id: str | None = None
    ) -> dict[str, Any]: ...


class LakeSoulStore:
    """Lake-backed soul at ``hermes/{instance}/config/soul.json``."""

    def get(self, instance_id: str | None = None) -> dict[str, Any]:
        iid = validate_instance_id(instance_id)
        key = soul_key(iid)
        if not lake_s3.lake_configured():
            raise ConfigStoreError(
                "Private lake S3 is not configured for soul store"
            )
        try:
            raw, _ = lake_s3.get_bytes(key)
        except lake_s3.LakeObjectNotFoundError as exc:
            raise ConfigNotFoundError(f"soul not found for instance: {iid}") from exc
        except lake_s3.LakeNotConfiguredError as exc:
            raise ConfigStoreError(str(exc)) from exc
        except Exception as exc:
            logger.warning("soul get failed: %s", type(exc).__name__)
            raise ConfigStoreError("Soul get failed") from exc
        try:
            data = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError as exc:
            raise ConfigStoreError("Soul object is not valid JSON") from exc
        if not isinstance(data, dict):
            raise ConfigStoreError("Soul object must be a JSON object")
        return {
            "instance_id": data.get("instance_id") or iid,
            "payload": data.get("payload"),
            "updated_at": data.get("updated_at"),
        }

    def put(
        self, payload: dict[str, Any], instance_id: str | None = None
    ) -> dict[str, Any]:
        iid = validate_instance_id(instance_id)
        body = validate_soul_payload(payload)
        now = _utcnow()
        entry = {
            "instance_id": iid,
            "payload": body,
            "updated_at": now.isoformat(),
        }
        if not lake_s3.lake_configured():
            raise ConfigStoreError(
                "Private lake S3 is not configured for soul store"
            )
        try:
            lake_s3.put_bytes(
                soul_key(iid),
                json.dumps(entry, ensure_ascii=False, default=_json_default).encode(
                    "utf-8"
                ),
                content_type="application/json",
            )
        except (LakeNotConfiguredError, lake_s3.LakeNotConfiguredError) as exc:
            raise ConfigStoreError(str(exc)) from exc
        except Exception as exc:
            logger.warning("soul put failed: %s", type(exc).__name__)
            raise ConfigStoreError("Soul put failed") from exc
        return {
            "instance_id": iid,
            "payload": body,
            "updated_at": now,
        }


class InMemorySoulStore:
    """Process-local store for unit / API tests (no lake)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._data: dict[str, dict[str, Any]] = {}

    def get(self, instance_id: str | None = None) -> dict[str, Any]:
        iid = validate_instance_id(instance_id)
        with self._lock:
            entry = self._data.get(iid)
            if entry is None:
                raise ConfigNotFoundError(f"soul not found for instance: {iid}")
            return dict(entry)

    def put(
        self, payload: dict[str, Any], instance_id: str | None = None
    ) -> dict[str, Any]:
        iid = validate_instance_id(instance_id)
        body = validate_soul_payload(payload)
        entry = {
            "instance_id": iid,
            "payload": body,
            "updated_at": _utcnow(),
        }
        with self._lock:
            self._data[iid] = entry
        return dict(entry)

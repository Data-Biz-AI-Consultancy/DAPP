"""Durable agent working-memory KV — lake ``hermes/{id}/state/…`` + in-memory tests."""

from __future__ import annotations

import json
import logging
import threading
from datetime import date, datetime, timedelta, timezone
from typing import Any, Protocol

from src.ai.hermes_layout import state_key, state_prefix
from src.ai.state.errors import StateNotFoundError, StateStoreError, StateValidationError
from src.ai.state.validation import (
    validate_key,
    validate_namespace,
    validate_ttl_seconds,
    validate_value_size,
)
from src.lake.errors import LakeNotConfiguredError
from src.utils import lake_s3

logger = logging.getLogger("dapp.state.kv")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _json_default(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _is_expired(expires_at: datetime | str | None, *, now: datetime | None = None) -> bool:
    if expires_at is None:
        return False
    if isinstance(expires_at, str):
        text = expires_at.strip()
        if not text:
            return False
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            expires_at = datetime.fromisoformat(text)
        except ValueError:
            return False
    current = now or _utcnow()
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return expires_at <= current


def _parse_dt(value: Any) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    text = str(value).strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


class AgentKvStore(Protocol):
    def put(
        self,
        namespace: str,
        key: str,
        value: Any,
        ttl_seconds: int | None = None,
    ) -> dict[str, Any]: ...

    def get(self, namespace: str, key: str) -> dict[str, Any]: ...

    def delete(self, namespace: str, key: str) -> dict[str, Any]: ...

    def list_keys(
        self, namespace: str, *, include_values: bool = False
    ) -> list[dict[str, Any]]: ...

    def export_all(
        self, namespace: str | None = None
    ) -> list[dict[str, Any]]: ...


class LakeAgentKvStore:
    """Lake-backed KV at ``hermes/{instance}/state/{namespace}/{key}.json``."""

    def put(
        self,
        namespace: str,
        key: str,
        value: Any,
        ttl_seconds: int | None = None,
    ) -> dict[str, Any]:
        ns = validate_namespace(namespace)
        k = validate_key(key)
        validate_value_size(value)
        ttl = validate_ttl_seconds(ttl_seconds)
        now = _utcnow()
        expires_at = (now + timedelta(seconds=ttl)) if ttl is not None else None
        entry = {
            "namespace": ns,
            "key": k,
            "value": value,
            "updated_at": now.isoformat(),
            "expires_at": expires_at.isoformat() if expires_at else None,
        }
        self._put_entry(ns, k, entry)
        return {
            "namespace": ns,
            "key": k,
            "value": value,
            "updated_at": now,
            "expires_at": expires_at,
        }

    def get(self, namespace: str, key: str) -> dict[str, Any]:
        ns = validate_namespace(namespace)
        k = validate_key(key)
        entry = self._get_entry(ns, k)
        if entry is None:
            raise StateNotFoundError(f"state key not found: {ns}/{k}")
        expires_at = _parse_dt(entry.get("expires_at"))
        if _is_expired(expires_at):
            self.delete(ns, k)
            raise StateNotFoundError(f"state key not found: {ns}/{k}")
        return {
            "namespace": entry["namespace"],
            "key": entry["key"],
            "value": entry.get("value"),
            "updated_at": _parse_dt(entry.get("updated_at")) or entry.get("updated_at"),
            "expires_at": expires_at,
        }

    def delete(self, namespace: str, key: str) -> dict[str, Any]:
        ns = validate_namespace(namespace)
        k = validate_key(key)
        object_key = state_key(ns, k)
        self._require()
        deleted = False
        try:
            if lake_s3.head_key(object_key) is not None:
                lake_s3.delete_key(object_key)
                deleted = True
        except lake_s3.LakeNotConfiguredError as exc:
            raise StateStoreError(str(exc)) from exc
        except Exception as exc:
            logger.warning("state delete failed: %s", type(exc).__name__)
            raise StateStoreError("State delete failed") from exc
        return {
            "status": "deleted",
            "namespace": ns,
            "key": k,
            "deleted": deleted,
        }

    def list_keys(
        self, namespace: str, *, include_values: bool = False
    ) -> list[dict[str, Any]]:
        ns = validate_namespace(namespace)
        items = self._list_namespace(ns)
        result: list[dict[str, Any]] = []
        for entry in items:
            expires_at = _parse_dt(entry.get("expires_at"))
            if _is_expired(expires_at):
                self.delete(ns, str(entry["key"]))
                continue
            item = {
                "namespace": entry["namespace"],
                "key": entry["key"],
                "updated_at": _parse_dt(entry.get("updated_at")) or entry.get("updated_at"),
                "expires_at": expires_at,
            }
            if include_values:
                item["value"] = entry.get("value")
            result.append(item)
        result.sort(key=lambda e: e["key"])
        return result

    def export_all(
        self, namespace: str | None = None
    ) -> list[dict[str, Any]]:
        ns = validate_namespace(namespace) if namespace is not None else None
        if ns is not None:
            items = self._list_namespace(ns)
        else:
            items = self._list_all()
        out: list[dict[str, Any]] = []
        for entry in items:
            expires_at = _parse_dt(entry.get("expires_at"))
            if _is_expired(expires_at):
                self.delete(str(entry["namespace"]), str(entry["key"]))
                continue
            out.append(
                {
                    "namespace": entry["namespace"],
                    "key": entry["key"],
                    "value": entry.get("value"),
                    "updated_at": _parse_dt(entry.get("updated_at"))
                    or entry.get("updated_at"),
                    "expires_at": expires_at,
                }
            )
        out.sort(key=lambda e: (e["namespace"], e["key"]))
        return out

    def _require(self) -> None:
        if not lake_s3.lake_configured():
            raise StateStoreError(
                "Private lake S3 is not configured for state store"
            )

    def _put_entry(self, namespace: str, key: str, entry: dict[str, Any]) -> None:
        self._require()
        try:
            lake_s3.put_bytes(
                state_key(namespace, key),
                json.dumps(entry, ensure_ascii=False, default=_json_default).encode(
                    "utf-8"
                ),
                content_type="application/json",
            )
        except (LakeNotConfiguredError, lake_s3.LakeNotConfiguredError) as exc:
            raise StateStoreError(str(exc)) from exc
        except Exception as exc:
            logger.warning("state put failed: %s", type(exc).__name__)
            raise StateStoreError("State put failed") from exc

    def _get_entry(self, namespace: str, key: str) -> dict[str, Any] | None:
        self._require()
        try:
            raw, _ = lake_s3.get_bytes(state_key(namespace, key))
        except lake_s3.LakeObjectNotFoundError:
            return None
        except lake_s3.LakeNotConfiguredError as exc:
            raise StateStoreError(str(exc)) from exc
        except Exception as exc:
            logger.warning("state get failed: %s", type(exc).__name__)
            raise StateStoreError("State get failed") from exc
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise StateStoreError("State object must be a JSON object")
        return data

    def _list_namespace(self, namespace: str) -> list[dict[str, Any]]:
        self._require()
        prefix = state_prefix(namespace)
        try:
            listed = lake_s3.list_keys(prefix, max_keys=1000)
        except lake_s3.LakeNotConfiguredError as exc:
            raise StateStoreError(str(exc)) from exc
        except Exception as exc:
            logger.warning("state list failed: %s", type(exc).__name__)
            raise StateStoreError("State list failed") from exc
        rows: list[dict[str, Any]] = []
        for obj in listed.get("objects") or []:
            key = obj.get("key") if isinstance(obj, dict) else None
            if not key or not str(key).endswith(".json"):
                continue
            try:
                raw, _ = lake_s3.get_bytes(str(key))
                data = json.loads(raw.decode("utf-8"))
            except Exception:
                continue
            if isinstance(data, dict):
                rows.append(data)
        return rows

    def _list_all(self) -> list[dict[str, Any]]:
        self._require()
        prefix = state_prefix(None)
        try:
            listed = lake_s3.list_keys(prefix, max_keys=1000)
        except lake_s3.LakeNotConfiguredError as exc:
            raise StateStoreError(str(exc)) from exc
        except Exception as exc:
            logger.warning("state export failed: %s", type(exc).__name__)
            raise StateStoreError("State export failed") from exc
        rows: list[dict[str, Any]] = []
        for obj in listed.get("objects") or []:
            key = obj.get("key") if isinstance(obj, dict) else None
            if not key or not str(key).endswith(".json"):
                continue
            try:
                raw, _ = lake_s3.get_bytes(str(key))
                data = json.loads(raw.decode("utf-8"))
            except Exception:
                continue
            if isinstance(data, dict):
                rows.append(data)
        return rows


class InMemoryAgentKvStore:
    """Process-local store for unit / API tests (no lake)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._data: dict[tuple[str, str], dict[str, Any]] = {}

    def put(
        self,
        namespace: str,
        key: str,
        value: Any,
        ttl_seconds: int | None = None,
    ) -> dict[str, Any]:
        ns = validate_namespace(namespace)
        k = validate_key(key)
        validate_value_size(value)
        ttl = validate_ttl_seconds(ttl_seconds)
        now = _utcnow()
        expires_at = (now + timedelta(seconds=ttl)) if ttl is not None else None
        entry = {
            "namespace": ns,
            "key": k,
            "value": value,
            "updated_at": now,
            "expires_at": expires_at,
        }
        with self._lock:
            self._data[(ns, k)] = entry
        return dict(entry)

    def get(self, namespace: str, key: str) -> dict[str, Any]:
        ns = validate_namespace(namespace)
        k = validate_key(key)
        with self._lock:
            entry = self._data.get((ns, k))
            if entry is None:
                raise StateNotFoundError(f"state key not found: {ns}/{k}")
            if _is_expired(entry["expires_at"]):
                del self._data[(ns, k)]
                raise StateNotFoundError(f"state key not found: {ns}/{k}")
            return dict(entry)

    def delete(self, namespace: str, key: str) -> dict[str, Any]:
        ns = validate_namespace(namespace)
        k = validate_key(key)
        with self._lock:
            deleted = self._data.pop((ns, k), None) is not None
        return {
            "status": "deleted",
            "namespace": ns,
            "key": k,
            "deleted": deleted,
        }

    def list_keys(
        self, namespace: str, *, include_values: bool = False
    ) -> list[dict[str, Any]]:
        ns = validate_namespace(namespace)
        now = _utcnow()
        with self._lock:
            expired = [
                pair
                for pair, entry in self._data.items()
                if pair[0] == ns and _is_expired(entry["expires_at"], now=now)
            ]
            for pair in expired:
                del self._data[pair]
            items = [
                entry
                for pair, entry in self._data.items()
                if pair[0] == ns
            ]
        items.sort(key=lambda e: e["key"])
        result: list[dict[str, Any]] = []
        for entry in items:
            item = {
                "namespace": entry["namespace"],
                "key": entry["key"],
                "updated_at": entry["updated_at"],
                "expires_at": entry["expires_at"],
            }
            if include_values:
                item["value"] = entry["value"]
            result.append(item)
        return result

    def export_all(
        self, namespace: str | None = None
    ) -> list[dict[str, Any]]:
        ns = validate_namespace(namespace) if namespace is not None else None
        now = _utcnow()
        with self._lock:
            if ns is not None:
                expired = [
                    pair
                    for pair, entry in self._data.items()
                    if pair[0] == ns and _is_expired(entry["expires_at"], now=now)
                ]
            else:
                expired = [
                    pair
                    for pair, entry in self._data.items()
                    if _is_expired(entry["expires_at"], now=now)
                ]
            for pair in expired:
                del self._data[pair]
            if ns is not None:
                items = [
                    entry
                    for pair, entry in self._data.items()
                    if pair[0] == ns
                ]
            else:
                items = list(self._data.values())
        items.sort(key=lambda e: (e["namespace"], e["key"]))
        return [
            {
                "namespace": entry["namespace"],
                "key": entry["key"],
                "value": entry["value"],
                "updated_at": entry["updated_at"],
                "expires_at": entry["expires_at"],
            }
            for entry in items
        ]

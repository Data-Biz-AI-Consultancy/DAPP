"""Lake-backed (and in-memory) persistence for Hermes memories.

Layout under ``hermes/{instance}/memories/``::

    staging/{content_hash}.json
    embeddings/{source}/{id}.json   # includes float[] embedding
    facts/{id}.json
    events/{id}.json
"""

from __future__ import annotations

import json
import logging
import threading
import uuid
from datetime import date, datetime, timezone
from functools import lru_cache
from typing import Any, Iterator, Protocol

from src.ai.hermes_layout import (
    embedding_key,
    embeddings_prefix,
    event_key,
    fact_key,
    memory_backend,
    memories_prefix,
    resolve_instance_id,
    staging_key,
)
from src.ai.memory.errors import MemoryStoreError
from src.lake.errors import LakeNotConfiguredError
from src.utils import lake_s3

logger = logging.getLogger("dapp.memory.lake")

MEMORY_TABLES = ("facts", "events", "staging", "embeddings")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _json_default(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _dumps(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, ensure_ascii=False, default=_json_default).encode(
        "utf-8"
    )


def _loads(raw: bytes) -> dict[str, Any]:
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise MemoryStoreError("Memory object must be a JSON object")
    return data


class MemoryLakeStore(Protocol):
    def put_staging(self, row: dict[str, Any]) -> dict[str, Any]: ...

    def get_staging(self, content_hash: str) -> dict[str, Any] | None: ...

    def list_staging(self, *, limit: int | None = None) -> list[dict[str, Any]]: ...

    def mark_staging_processed(self, content_hash: str) -> None: ...

    def put_embedding(
        self, source: str, row: dict[str, Any]
    ) -> dict[str, Any]: ...

    def list_embeddings(
        self, source: str, *, limit: int | None = None
    ) -> list[dict[str, Any]]: ...

    def put_fact(self, row: dict[str, Any]) -> dict[str, Any]: ...

    def list_facts(self, *, limit: int | None = None) -> list[dict[str, Any]]: ...

    def facts_for_source(self, source_table: str, source_id: str) -> list[dict[str, Any]]: ...

    def put_event(self, row: dict[str, Any]) -> dict[str, Any]: ...

    def list_events(self, *, limit: int | None = None) -> list[dict[str, Any]]: ...

    def events_for_source(
        self, source_table: str, source_id: str
    ) -> list[dict[str, Any]]: ...

    def iter_export(self, table: str) -> Iterator[dict[str, Any]]: ...


class InMemoryMemoryStore:
    """Process-local memory store for unit / API tests."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._staging: dict[str, dict[str, Any]] = {}
        self._embeddings: dict[tuple[str, str], dict[str, Any]] = {}
        self._facts: dict[str, dict[str, Any]] = {}
        self._events: dict[str, dict[str, Any]] = {}

    def put_staging(self, row: dict[str, Any]) -> dict[str, Any]:
        content_hash = str(row["content_hash"])
        entry = dict(row)
        entry.setdefault("processed", 0)
        entry.setdefault("created_at", _utcnow().isoformat())
        with self._lock:
            self._staging[content_hash] = entry
        return dict(entry)

    def get_staging(self, content_hash: str) -> dict[str, Any] | None:
        with self._lock:
            entry = self._staging.get(content_hash)
            return dict(entry) if entry else None

    def list_staging(self, *, limit: int | None = None) -> list[dict[str, Any]]:
        with self._lock:
            rows = [dict(v) for v in self._staging.values()]
        rows.sort(key=lambda r: str(r.get("created_at") or ""))
        if limit is not None:
            rows = rows[: max(0, int(limit))]
        return rows

    def mark_staging_processed(self, content_hash: str) -> None:
        with self._lock:
            entry = self._staging.get(content_hash)
            if entry is not None:
                entry["processed"] = 1

    def put_embedding(self, source: str, row: dict[str, Any]) -> dict[str, Any]:
        row_id = str(row["id"])
        entry = dict(row)
        entry["source"] = source
        with self._lock:
            self._embeddings[(source, row_id)] = entry
        return dict(entry)

    def list_embeddings(
        self, source: str, *, limit: int | None = None
    ) -> list[dict[str, Any]]:
        with self._lock:
            rows = [
                dict(v)
                for (src, _), v in self._embeddings.items()
                if src == source
            ]
        rows.sort(key=lambda r: str(r.get("id") or ""))
        if limit is not None:
            rows = rows[: max(0, int(limit))]
        return rows

    def put_fact(self, row: dict[str, Any]) -> dict[str, Any]:
        fact_id = str(row.get("id") or uuid.uuid4())
        entry = dict(row)
        entry["id"] = fact_id
        entry.setdefault("created_at", _utcnow().isoformat())
        entry.setdefault("updated_at", entry["created_at"])
        with self._lock:
            self._facts[fact_id] = entry
        return dict(entry)

    def list_facts(self, *, limit: int | None = None) -> list[dict[str, Any]]:
        with self._lock:
            rows = [dict(v) for v in self._facts.values()]
        rows.sort(key=lambda r: str(r.get("created_at") or ""))
        if limit is not None:
            rows = rows[: max(0, int(limit))]
        return rows

    def facts_for_source(
        self, source_table: str, source_id: str
    ) -> list[dict[str, Any]]:
        with self._lock:
            return [
                dict(v)
                for v in self._facts.values()
                if v.get("source_table") == source_table
                and v.get("source_id") == source_id
            ]

    def put_event(self, row: dict[str, Any]) -> dict[str, Any]:
        event_id = str(row.get("id") or uuid.uuid4())
        entry = dict(row)
        entry["id"] = event_id
        entry.setdefault("created_at", _utcnow().isoformat())
        with self._lock:
            self._events[event_id] = entry
        return dict(entry)

    def list_events(self, *, limit: int | None = None) -> list[dict[str, Any]]:
        with self._lock:
            rows = [dict(v) for v in self._events.values()]
        rows.sort(key=lambda r: str(r.get("created_at") or ""))
        if limit is not None:
            rows = rows[: max(0, int(limit))]
        return rows

    def events_for_source(
        self, source_table: str, source_id: str
    ) -> list[dict[str, Any]]:
        with self._lock:
            return [
                dict(v)
                for v in self._events.values()
                if v.get("source_table") == source_table
                and v.get("source_id") == source_id
            ]

    def iter_export(self, table: str) -> Iterator[dict[str, Any]]:
        if table == "facts":
            yield from self.list_facts()
        elif table == "events":
            yield from self.list_events()
        elif table == "staging":
            yield from self.list_staging()
        elif table == "embeddings":
            with self._lock:
                rows = [dict(v) for v in self._embeddings.values()]
            rows.sort(key=lambda r: (str(r.get("source") or ""), str(r.get("id") or "")))
            yield from rows
        else:
            raise MemoryStoreError(f"Unknown export table: {table}")


class S3MemoryStore:
    """SeaweedFS / S3-backed Hermes memories store."""

    def __init__(self, instance_id: str | None = None) -> None:
        self.instance_id = resolve_instance_id(instance_id)

    def _require(self) -> None:
        if not lake_s3.lake_configured():
            raise LakeNotConfiguredError(
                "Private lake S3 is not configured "
                "(set LAKE_S3_ENDPOINT, LAKE_S3_ACCESS_KEY, LAKE_S3_SECRET_KEY, LAKE_S3_BUCKET)"
            )

    def _put_json(self, key: str, payload: dict[str, Any]) -> None:
        self._require()
        try:
            lake_s3.put_bytes(key, _dumps(payload), content_type="application/json")
        except lake_s3.LakeNotConfiguredError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.warning("memory put failed: %s", type(exc).__name__)
            raise MemoryStoreError("Memory store write failed") from exc

    def _get_json(self, key: str) -> dict[str, Any] | None:
        self._require()
        try:
            raw, _ = lake_s3.get_bytes(key)
        except lake_s3.LakeObjectNotFoundError:
            return None
        except lake_s3.LakeNotConfiguredError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.warning("memory get failed: %s", type(exc).__name__)
            raise MemoryStoreError("Memory store read failed") from exc
        return _loads(raw)

    def _list_json(self, prefix: str, *, limit: int | None = None) -> list[dict[str, Any]]:
        self._require()
        try:
            listed = lake_s3.list_keys(prefix, max_keys=1000)
        except lake_s3.LakeNotConfiguredError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.warning("memory list failed: %s", type(exc).__name__)
            raise MemoryStoreError("Memory store list failed") from exc
        rows: list[dict[str, Any]] = []
        for obj in listed.get("objects") or []:
            key = obj.get("key") if isinstance(obj, dict) else None
            if not key or not str(key).endswith(".json"):
                continue
            row = self._get_json(str(key))
            if row is not None:
                rows.append(row)
            if limit is not None and len(rows) >= int(limit):
                break
        return rows

    def put_staging(self, row: dict[str, Any]) -> dict[str, Any]:
        content_hash = str(row["content_hash"])
        entry = dict(row)
        entry.setdefault("processed", 0)
        entry.setdefault("created_at", _utcnow().isoformat())
        self._put_json(staging_key(content_hash, self.instance_id), entry)
        return entry

    def get_staging(self, content_hash: str) -> dict[str, Any] | None:
        return self._get_json(staging_key(content_hash, self.instance_id))

    def list_staging(self, *, limit: int | None = None) -> list[dict[str, Any]]:
        rows = self._list_json(
            memories_prefix("staging", self.instance_id), limit=limit
        )
        rows.sort(key=lambda r: str(r.get("created_at") or ""))
        return rows

    def mark_staging_processed(self, content_hash: str) -> None:
        entry = self.get_staging(content_hash)
        if entry is None:
            return
        entry["processed"] = 1
        self._put_json(staging_key(content_hash, self.instance_id), entry)

    def put_embedding(self, source: str, row: dict[str, Any]) -> dict[str, Any]:
        row_id = str(row["id"])
        entry = dict(row)
        entry["source"] = source
        self._put_json(embedding_key(source, row_id, self.instance_id), entry)
        return entry

    def list_embeddings(
        self, source: str, *, limit: int | None = None
    ) -> list[dict[str, Any]]:
        rows = self._list_json(
            embeddings_prefix(source, self.instance_id), limit=limit
        )
        rows.sort(key=lambda r: str(r.get("id") or ""))
        return rows

    def put_fact(self, row: dict[str, Any]) -> dict[str, Any]:
        fact_id = str(row.get("id") or uuid.uuid4())
        entry = dict(row)
        entry["id"] = fact_id
        entry.setdefault("created_at", _utcnow().isoformat())
        entry.setdefault("updated_at", entry["created_at"])
        self._put_json(fact_key(fact_id, self.instance_id), entry)
        return entry

    def list_facts(self, *, limit: int | None = None) -> list[dict[str, Any]]:
        rows = self._list_json(memories_prefix("facts", self.instance_id), limit=limit)
        rows.sort(key=lambda r: str(r.get("created_at") or ""))
        return rows

    def facts_for_source(
        self, source_table: str, source_id: str
    ) -> list[dict[str, Any]]:
        return [
            row
            for row in self.list_facts()
            if row.get("source_table") == source_table
            and row.get("source_id") == source_id
        ]

    def put_event(self, row: dict[str, Any]) -> dict[str, Any]:
        event_id = str(row.get("id") or uuid.uuid4())
        entry = dict(row)
        entry["id"] = event_id
        entry.setdefault("created_at", _utcnow().isoformat())
        self._put_json(event_key(event_id, self.instance_id), entry)
        return entry

    def list_events(self, *, limit: int | None = None) -> list[dict[str, Any]]:
        rows = self._list_json(
            memories_prefix("events", self.instance_id), limit=limit
        )
        rows.sort(key=lambda r: str(r.get("created_at") or ""))
        return rows

    def events_for_source(
        self, source_table: str, source_id: str
    ) -> list[dict[str, Any]]:
        return [
            row
            for row in self.list_events()
            if row.get("source_table") == source_table
            and row.get("source_id") == source_id
        ]

    def iter_export(self, table: str) -> Iterator[dict[str, Any]]:
        if table == "facts":
            yield from self.list_facts()
        elif table == "events":
            yield from self.list_events()
        elif table == "staging":
            yield from self.list_staging()
        elif table == "embeddings":
            # All sources under embeddings/
            yield from self._list_json(
                embeddings_prefix(None, self.instance_id)
            )
        else:
            raise MemoryStoreError(f"Unknown export table: {table}")


@lru_cache(maxsize=1)
def get_memory_store() -> MemoryLakeStore:
    backend = memory_backend()
    if backend == "memory":
        return InMemoryMemoryStore()
    return S3MemoryStore()


def clear_memory_store_cache() -> None:
    get_memory_store.cache_clear()

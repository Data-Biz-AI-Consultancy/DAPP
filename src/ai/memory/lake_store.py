"""Memory store protocol, in-memory test store, and backend factory.

Live memories persist in dedicated pgvector Postgres. ``MEMORY_BACKEND=memory``
selects the process-local store used by unit tests.
"""

from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any, Iterator, Protocol

from src.ai.hermes_layout import memory_backend

MEMORY_TABLES = ("memories",)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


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
        row_id = str(row.get("id") or row["content_hash"])
        entry = dict(row)
        entry["id"] = row_id
        entry.setdefault("processed", 0)
        entry.setdefault("created_at", _utcnow().isoformat())
        with self._lock:
            self._staging[row_id] = entry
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
            rows = []
            for (src, row_id), value in self._embeddings.items():
                if src != source:
                    continue
                entry = dict(value)
                staged = self._staging.get(row_id) or {}
                entry.setdefault("title", staged.get("title"))
                entry.setdefault("category", staged.get("category"))
                entry.setdefault("taxonomy", staged.get("taxonomy"))
                entry.setdefault("created_at", staged.get("created_at"))
                entry.setdefault("updated_at", staged.get("updated_at"))
                entry.setdefault(
                    "ontology_concepts", staged.get("ontology_concepts") or []
                )
                rows.append(entry)
        rows.sort(key=lambda r: str(r.get("id") or ""))
        if limit is not None:
            rows = rows[: max(0, int(limit))]
        return rows

    def list_for_map(
        self, *, taxonomy: str | None = None, limit: int | None = None
    ) -> list[dict[str, Any]]:
        rows = self.list_embeddings("agent_memories")
        if taxonomy:
            rows = [row for row in rows if row.get("taxonomy") == taxonomy]
        rows.sort(key=lambda r: str(r.get("created_at") or ""), reverse=True)
        if limit is not None:
            rows = rows[: max(0, int(limit))]
        return rows

    def neighbor_search(
        self, memory_id: str, vector: list[float], limit: int
    ) -> list[dict[str, Any]]:
        from src.ai.search.cosine import cosine_rank

        rows = [
            row
            for row in self.list_embeddings("agent_memories")
            if str(row.get("id") or "") != str(memory_id)
        ]
        return cosine_rank(vector, rows, limit=max(1, int(limit)))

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
        if table in {"memories", "staging", "embeddings"}:
            with self._lock:
                rows = [dict(v) for v in self._staging.values()]
                embeddings = {
                    row_id: dict(item)
                    for (src, row_id), item in self._embeddings.items()
                    if src == "agent_memories"
                }
            for row in rows:
                row_id = str(row.get("id") or row.get("content_hash") or "")
                embedded = embeddings.get(row_id)
                if embedded:
                    row["embedding"] = embedded.get("embedding")
                    row.setdefault("metadata", embedded.get("metadata") or {})
            rows.sort(key=lambda r: str(r.get("created_at") or r.get("id") or ""))
            yield from rows
        else:
            from src.ai.memory.errors import MemoryStoreError

            raise MemoryStoreError(f"Unknown export table: {table}")


@lru_cache(maxsize=1)
def get_memory_store() -> MemoryLakeStore:
    backend = memory_backend()
    if backend == "memory":
        return InMemoryMemoryStore()
    from src.ai.memory.pg_store import PostgresMemoryStore

    return PostgresMemoryStore()


def clear_memory_store_cache() -> None:
    get_memory_store.cache_clear()

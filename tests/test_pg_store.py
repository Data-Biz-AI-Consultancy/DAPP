"""PostgresMemoryStore SQL contract with a fake engine (no live Postgres)."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

import pytest

from src.ai.memory.embeddings import EMBEDDING_DIM
from src.ai.memory.errors import MemoryStoreError
from src.ai.memory.pg_store import PostgresMemoryStore, _as_dict, _row


def _vector() -> list[float]:
    values = [0.0] * EMBEDDING_DIM
    values[0] = 1.0
    return values


class _Result:
    def __init__(self, rows=None, rowcount=1):
        self._rows = list(rows or [])
        self.rowcount = rowcount

    def mappings(self):
        return list(self._rows)


class _Conn:
    def __init__(self, owner: "_Engine"):
        self.owner = owner

    def execute(self, statement, params=None):
        sql = str(statement)
        self.owner.calls.append((sql, dict(params or {})))
        if self.owner.fail:
            raise RuntimeError("db down")
        if "UPDATE memories.agent_memories" in sql:
            return _Result(rowcount=self.owner.update_rowcount)
        if "FROM memories.agent_memories" in sql or "SELECT" in sql:
            return _Result(rows=self.owner.rows)
        return _Result()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class _Engine:
    def __init__(self):
        self.calls: list[tuple[str, dict]] = []
        self.rows: list[dict] = []
        self.fail = False
        self.update_rowcount = 1

    def begin(self):
        return _Conn(self)

    def connect(self):
        return _Conn(self)


@pytest.fixture
def store(monkeypatch):
    engine = _Engine()
    monkeypatch.setattr("src.ai.memory.pg_store.ensure_schema", lambda: None)
    monkeypatch.setattr("src.ai.memory.pg_store.get_vector_db_engine", lambda: engine)
    monkeypatch.setenv("HERMES_INSTANCE_ID", "inst-1")
    item = PostgresMemoryStore()
    item._engine_obj = engine  # type: ignore[attr-defined]
    return item


def _row_fixture(**overrides):
    row = {
        "id": UUID("123e4567-e89b-12d3-a456-426614174000"),
        "title": "Note",
        "content": "hello",
        "category": "sales",
        "taxonomy": "semantic",
        "metadata": '{"ticket":"T-1"}',
        "ingested_by": "ricc",
        "ingested_by_name": "Ricc",
        "embedding": "[1.0,0.0]",
        "created_at": datetime(2026, 12, 24, tzinfo=timezone.utc),
        "updated_at": datetime(2026, 12, 24, tzinfo=timezone.utc),
        "instance_id": "inst-1",
    }
    row.update(overrides)
    return row


def test_row_helpers_normalize_types():
    assert _as_dict({"a": 1}) == {"a": 1}
    assert _as_dict('{"a": 1}') == {"a": 1}
    assert _as_dict("") == {}
    assert _as_dict(None) == {}
    parsed = _row(_row_fixture())
    assert parsed["id"] == "123e4567-e89b-12d3-a456-426614174000"
    assert parsed["metadata"] == {"ticket": "T-1"}
    assert parsed["embedding"][0] == pytest.approx(1.0)
    assert parsed["created_at"].startswith("2026-12-24")
    assert "instance_id" not in parsed


def test_put_staging_requires_contract_fields(store):
    base = {
        "id": "123e4567-e89b-12d3-a456-426614174000",
        "title": "Note",
        "content": "hello",
        "taxonomy": "semantic",
        "embedding": _vector(),
        "ingested_by": "ricc",
        "ingested_by_name": "Ricc",
    }
    with pytest.raises(MemoryStoreError, match="title is required"):
        store.put_staging({**base, "title": "  "})
    with pytest.raises(MemoryStoreError, match="taxonomy is required"):
        store.put_staging({**base, "taxonomy": ""})
    with pytest.raises(MemoryStoreError, match="embedding is required"):
        store.put_staging({**base, "embedding": None})
    with pytest.raises(MemoryStoreError, match="embedding is invalid"):
        store.put_staging({**base, "embedding": [0.1, 0.2]})


def test_put_staging_upserts_uuid_and_vector(store):
    engine = store._engine_obj
    row_id = "123e4567-e89b-12d3-a456-426614174000"
    stored = store.put_staging(
        {
            "id": row_id,
            "title": "Note",
            "content": "hello",
            "category": "sales",
            "taxonomy": "semantic",
            "metadata": {"ticket": "T-1"},
            "ingested_by": "ricc",
            "ingested_by_name": "Ricc",
            "embedding": _vector(),
        }
    )
    assert stored["id"] == row_id
    sql, params = engine.calls[-1]
    assert "CAST(:id AS uuid)" in sql
    assert "CAST(:embedding AS vector)" in sql
    assert "ON CONFLICT (instance_id, id)" in sql
    assert params["instance_id"] == "inst-1"
    assert params["taxonomy"] == "semantic"
    assert params["embedding"].startswith("[")


def test_put_staging_write_failure(store):
    store._engine_obj.fail = True
    with pytest.raises(MemoryStoreError, match="write failed"):
        store.put_staging(
            {
                "id": "123e4567-e89b-12d3-a456-426614174000",
                "title": "Note",
                "content": "hello",
                "taxonomy": "semantic",
                "embedding": _vector(),
            }
        )


def test_get_and_list_staging_scope_instance(store):
    engine = store._engine_obj
    engine.rows = [_row_fixture()]
    got = store.get_staging("123e4567-e89b-12d3-a456-426614174000")
    assert got is not None
    assert got["taxonomy"] == "semantic"
    sql, params = engine.calls[-1]
    assert "instance_id = :instance_id" in sql
    assert params["instance_id"] == "inst-1"
    listed = store.list_staging(limit=5)
    assert listed[0]["title"] == "Note"
    sql, params = engine.calls[-1]
    assert "LIMIT :limit" in sql
    assert params["limit"] == 5


def test_search_embeddings_applies_filters(store):
    engine = store._engine_obj
    engine.rows = [
        {
            "id": UUID("123e4567-e89b-12d3-a456-426614174000"),
            "content": "hello",
            "category": "sales",
            "taxonomy": "semantic",
            "metadata": {},
            "score": 0.91,
        }
    ]
    hits = store.search_embeddings(
        "agent_memories",
        _vector(),
        3,
        category="sales",
        taxonomy="semantic",
    )
    assert hits[0]["score"] == pytest.approx(0.91)
    assert hits[0]["source"] == "agent_memories"
    sql, params = engine.calls[-1]
    assert "embedding <=> CAST(:query_vec AS vector)" in sql
    assert "AND category = :category" in sql
    assert "AND taxonomy = :taxonomy" in sql
    assert params["limit"] == 3
    with pytest.raises(MemoryStoreError, match="Unknown memory source"):
        store.search_embeddings("nope", _vector(), 1)


def test_put_and_list_embeddings(store):
    engine = store._engine_obj
    engine.rows = [_row_fixture()]
    updated = store.put_embedding(
        "agent_memories",
        {"id": "123e4567-e89b-12d3-a456-426614174000", "embedding": _vector()},
    )
    assert updated["source"] == "agent_memories"
    engine.update_rowcount = 0
    with pytest.raises(MemoryStoreError, match="row missing"):
        store.put_embedding(
            "agent_memories",
            {"id": "123e4567-e89b-12d3-a456-426614174000", "embedding": _vector()},
        )
    listed = store.list_embeddings("agent_memories")
    assert listed[0]["source"] == "agent_memories"
    with pytest.raises(MemoryStoreError, match="Unknown memory source"):
        store.list_embeddings("nope")


def test_export_aliases_and_noop_fact_event_api(store):
    engine = store._engine_obj
    engine.rows = [_row_fixture()]
    rows = list(store.iter_export("memories"))
    assert rows[0]["content"] == "hello"
    assert list(store.iter_export("staging"))
    with pytest.raises(MemoryStoreError, match="Unknown export table"):
        list(store.iter_export("facts"))
    assert store.put_fact({"id": "f1"})["id"] == "f1"
    assert store.list_facts() == []
    assert store.facts_for_source("t", "1") == []
    assert store.put_event({"id": "e1"})["id"] == "e1"
    assert store.list_events() == []
    assert store.events_for_source("t", "1") == []
    store.mark_staging_processed("x")

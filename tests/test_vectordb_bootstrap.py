"""pgvector schema bootstrap with a fake connection (no live Postgres)."""

from __future__ import annotations

import pytest

from src.ai.memory.errors import MemoryStoreError
from src.ai.vectordb import bootstrap
from src.ai.vectordb.schema import SCHEMA_STATEMENTS


class _Result:
    def __init__(self, rows=None, mapping_rows=None):
        self._rows = list(rows or [])
        self._mapping_rows = list(mapping_rows or [])

    def first(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return list(self._rows)

    def mappings(self):
        return list(self._mapping_rows)


class _Conn:
    def __init__(self, owner: "_Engine"):
        self.owner = owner

    def execute(self, statement, params=None):
        sql = " ".join(str(statement).split())
        self.owner.calls.append(sql)
        return self.owner.respond(sql)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class _Engine:
    def __init__(self):
        self.calls: list[str] = []
        self.legacy_columns = False
        self.shape = {
            "id": {"column_name": "id", "data_type": "uuid", "is_nullable": "NO"},
            "title": {"column_name": "title", "data_type": "character varying", "is_nullable": "NO"},
            "taxonomy": {
                "column_name": "taxonomy",
                "data_type": "character varying",
                "is_nullable": "NO",
            },
            "embedding": {
                "column_name": "embedding",
                "data_type": "USER-DEFINED",
                "is_nullable": "NO",
            },
        }
        self.taxonomy_column = True
        self.retired_labels = False
        self.constraint = (
            "CHECK ((taxonomy = ANY (ARRAY['episodic'::text, 'semantic'::text, "
            "'procedural'::text, 'sensory'::text])))"
        )
        self.public = False
        self.retired_schemas = False
        self.extensions = False
        self.vector = True
        self.fail = False

    def begin(self):
        if self.fail:
            raise RuntimeError("postgresql://dapp:secret@db/dapp boom")
        return _Conn(self)

    def connect(self):
        if self.fail:
            raise RuntimeError("db down")
        return _Conn(self)

    def respond(self, sql: str) -> _Result:
        lowered = sql.lower()
        if "caller_id" in lowered and "cleaned_content" in lowered:
            return _Result(rows=[("caller_id",)] if self.legacy_columns else [])
        if "data_type, is_nullable" in lowered:
            return _Result(mapping_rows=list(self.shape.values()))
        if "column_name = 'taxonomy'" in lowered:
            return _Result(rows=[(1,)] if self.taxonomy_column else [])
        if "not in ('episodic', 'semantic', 'procedural', 'sensory')" in lowered:
            return _Result(rows=[(1,)] if self.retired_labels else [])
        if "pg_get_constraintdef" in lowered:
            return _Result(rows=[(self.constraint,)] if self.constraint else [])
        if "nspname = 'public'" in lowered:
            return _Result(rows=[(1,)] if self.public else [])
        if "schema_name in ('staging'" in lowered:
            return _Result(rows=[(1,)] if self.retired_schemas else [])
        if "nspname = 'extensions'" in lowered:
            return _Result(rows=[(1,)] if self.extensions else [])
        if "extname = 'vector'" in lowered:
            return _Result(rows=[(1,)] if self.vector else [])
        return _Result()


@pytest.fixture
def fake_engine(monkeypatch):
    engine = _Engine()
    monkeypatch.setattr(bootstrap, "get_vector_db_engine", lambda: engine)
    bootstrap.reset_schema_ready()
    yield engine
    bootstrap.reset_schema_ready()


def test_ensure_schema_applies_ddl_and_caches(fake_engine):
    bootstrap.ensure_schema()
    assert bootstrap.schema_ready() is True
    blob = "\n".join(fake_engine.calls)
    for statement in SCHEMA_STATEMENTS:
        assert " ".join(statement.split()) in fake_engine.calls
    assert "DROP CONSTRAINT IF EXISTS agent_memories_category_check" in blob
    assert "ADD COLUMN IF NOT EXISTS taxonomy" in blob
    assert "ADD COLUMN IF NOT EXISTS ontology_concepts" in blob
    fake_engine.calls.clear()
    bootstrap.ensure_schema()
    assert fake_engine.calls == []


def test_ensure_schema_recreates_legacy_and_stale_shapes(fake_engine):
    fake_engine.legacy_columns = True
    bootstrap.ensure_schema()
    assert any("DROP TABLE IF EXISTS memories.agent_memories" in sql for sql in fake_engine.calls)

    bootstrap.reset_schema_ready()
    fake_engine.calls.clear()
    fake_engine.legacy_columns = False
    fake_engine.shape["id"] = {
        "column_name": "id",
        "data_type": "text",
        "is_nullable": "NO",
    }
    bootstrap.ensure_schema()
    assert any("DROP TABLE IF EXISTS memories.agent_memories" in sql for sql in fake_engine.calls)

    bootstrap.reset_schema_ready()
    fake_engine.calls.clear()
    fake_engine.shape["id"]["data_type"] = "uuid"
    fake_engine.shape["taxonomy"]["is_nullable"] = "YES"
    bootstrap.ensure_schema()
    assert any("DROP TABLE IF EXISTS memories.agent_memories" in sql for sql in fake_engine.calls)


def test_ensure_schema_recreates_retired_taxonomy_labels(fake_engine):
    fake_engine.retired_labels = True
    bootstrap.ensure_schema()
    assert any("DROP TABLE IF EXISTS memories.agent_memories" in sql for sql in fake_engine.calls)


def test_ensure_schema_replaces_stale_taxonomy_check(fake_engine):
    fake_engine.constraint = (
        "CHECK (((taxonomy IS NULL) OR (taxonomy = ANY "
        "(ARRAY['fact'::text, 'event'::text, 'episodic'::text]))))"
    )
    bootstrap.ensure_schema()
    blob = "\n".join(fake_engine.calls)
    assert "DROP CONSTRAINT IF EXISTS agent_memories_taxonomy_check" in blob
    assert "CHECK (taxonomy IN ('episodic', 'semantic', 'procedural', 'sensory'))" in blob


def test_ensure_schema_drops_retired_leftovers(fake_engine):
    fake_engine.public = True
    fake_engine.retired_schemas = True
    fake_engine.extensions = True
    bootstrap.ensure_schema()
    blob = "\n".join(fake_engine.calls)
    assert "DROP SCHEMA IF EXISTS staging CASCADE" in blob
    assert "DROP TABLE IF EXISTS extensions.alembic_version" in blob


def test_ensure_schema_failure_is_redacted(fake_engine):
    fake_engine.fail = True
    with pytest.raises(MemoryStoreError, match="schema bootstrap failed"):
        bootstrap.ensure_schema()
    assert bootstrap.schema_ready() is False


def test_vector_extension_present(fake_engine):
    assert bootstrap.vector_extension_present() is True
    fake_engine.vector = False
    assert bootstrap.vector_extension_present() is False
    fake_engine.fail = True
    assert bootstrap.vector_extension_present() is False

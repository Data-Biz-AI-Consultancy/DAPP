"""Live pgvector tests. CI sets DAPP_TEST_DATABASE_URL; local runs skip."""

from __future__ import annotations

import os
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import text

from src.ai.memory.embeddings import EMBEDDING_DIM
from src.ai.memory.lake_store import clear_memory_store_cache, get_memory_store
from src.ai.vectordb.bootstrap import ensure_schema, reset_schema_ready, vector_extension_present
from src.utils.db_clients import clear_vector_db_engine_cache, get_vector_db_engine

pytestmark = pytest.mark.skipif(
    not (os.getenv("DAPP_TEST_DATABASE_URL") or "").strip(),
    reason="DAPP_TEST_DATABASE_URL is unset",
)

INIT_SQL = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "ai"
    / "vectordb"
    / "init"
    / "00_create_memories_db.sh"
)


def _vector(axis: int = 0) -> list[float]:
    values = [0.0] * EMBEDDING_DIM
    values[axis] = 1.0
    return values


def _init_sql() -> str:
    text_body = INIT_SQL.read_text(encoding="utf-8")
    start = text_body.index("<<'SQL'") + len("<<'SQL'")
    end = text_body.index("\nSQL", start)
    return text_body[start:end].strip()


@pytest.fixture
def live_pg(monkeypatch):
    url = os.environ["DAPP_TEST_DATABASE_URL"].strip()
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.delenv("VECTOR_DATABASE_URL", raising=False)
    monkeypatch.setenv("MEMORY_BACKEND", "postgres")
    monkeypatch.setenv("HERMES_INSTANCE_ID", "ci-live")
    clear_vector_db_engine_cache()
    reset_schema_ready()
    clear_memory_store_cache()
    engine = get_vector_db_engine()
    with engine.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS memories"))
        for statement in _init_sql().split(";"):
            stmt = statement.strip()
            if stmt:
                conn.execute(text(stmt))
    reset_schema_ready()
    ensure_schema()
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM memories.agent_memories"))
    yield engine
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM memories.agent_memories"))
    clear_memory_store_cache()
    clear_vector_db_engine_cache()
    reset_schema_ready()


def test_live_init_and_bootstrap(live_pg):
    assert vector_extension_present() is True
    with live_pg.connect() as conn:
        schemas = {
            row[0]
            for row in conn.execute(
                text("SELECT nspname FROM pg_catalog.pg_namespace")
            )
        }
        assert "memories" in schemas
        assert "public" not in schemas
        columns = {
            row[0]: row[1]
            for row in conn.execute(
                text(
                    """
                    SELECT column_name, is_nullable
                    FROM information_schema.columns
                    WHERE table_schema = 'memories'
                      AND table_name = 'agent_memories'
                    """
                )
            )
        }
    assert columns["id"] == "NO"
    assert columns["title"] == "NO"
    assert columns["taxonomy"] == "NO"
    assert columns["embedding"] == "NO"
    assert "ontology_concepts" in columns


def test_live_store_ingest_search_export(live_pg, monkeypatch):
    row_id = str(uuid4())
    store = get_memory_store()
    store.put_staging(
        {
            "id": row_id,
            "title": "Pricing",
            "content": "enterprise pricing notes",
            "category": "sales",
            "taxonomy": "semantic",
            "metadata": {"ticket": "T-1"},
            "ingested_by": "ricc",
            "ingested_by_name": "Ricc",
            "embedding": _vector(0),
        }
    )
    got = store.get_staging(row_id)
    assert got is not None
    assert got["taxonomy"] == "semantic"
    assert got["category"] == "sales"
    hits = store.search_embeddings(
        "agent_memories",
        _vector(0),
        5,
        category="sales",
        taxonomy="semantic",
    )
    assert hits[0]["id"] == row_id
    assert hits[0]["score"] == pytest.approx(1.0, abs=1e-5)
    exported = list(store.iter_export("memories"))
    assert exported[0]["id"] == row_id

    monkeypatch.setattr(
        "src.ai.memory.ingest.encode_texts",
        lambda texts: [_vector(1) for _ in texts],
    )
    from src.ai.memory.ingest import ingest_memories

    result = ingest_memories(
        [
            {
                "id": str(uuid4()),
                "title": "Standup",
                "content": "discussed launch",
                "taxonomy": "episodic",
            }
        ],
        ingested_by="ricc",
        ingested_by_name="Ricc",
    )
    assert result["ingested"] == 1
    assert result["embedded"] == 1
    listed = store.list_staging()
    assert {row["taxonomy"] for row in listed} == {"semantic", "episodic"}


def test_live_knowledge_map_and_neighbors(live_pg, monkeypatch):
    first = str(uuid4())
    second = str(uuid4())
    store = get_memory_store()
    store.put_staging(
        {
            "id": first,
            "title": "Acme buyer",
            "content": "Acme buys annually",
            "category": "sales",
            "taxonomy": "semantic",
            "ontology_concepts": ["Customer"],
            "metadata": {},
            "ingested_by": "ricc",
            "ingested_by_name": "Ricc",
            "embedding": _vector(0),
        }
    )
    store.put_staging(
        {
            "id": second,
            "title": "Acme renewal",
            "content": "Acme renews in March",
            "category": "sales",
            "taxonomy": "semantic",
            "ontology_concepts": ["Customer"],
            "metadata": {},
            "ingested_by": "ricc",
            "ingested_by_name": "Ricc",
            "embedding": _vector(0),
        }
    )
    from src.ai.memory.explore import knowledge_map, memory_neighbors

    payload = knowledge_map()
    assert payload["memory_count"] == 2
    assert "embedding" not in str(payload)
    related = memory_neighbors(first)
    neighbor_ids = {item["id"] for item in related["neighbors"]}
    assert second in neighbor_ids
    mapped = store.list_for_map()
    assert {row["id"] for row in mapped} == {first, second}

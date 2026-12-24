"""pgvector memory helpers (no live Postgres required)."""

from __future__ import annotations

import pytest

from src.ai.memory.embeddings import EMBEDDING_DIM, parse_pgvector, to_pgvector
from src.ai.memory.errors import EmbeddingDimError
from src.ai.memory.search import search_memories
from src.ai.vectordb.schema import RETIRED_SCHEMA_RESET, SCHEMA_STATEMENTS


def test_to_pgvector_formats_unit_literal():
    values = [0.0] * EMBEDDING_DIM
    values[0] = 1.0
    literal = to_pgvector(values)
    assert literal.startswith("[")
    assert literal.endswith("]")
    assert parse_pgvector(literal)[0] == pytest.approx(1.0)


def test_to_pgvector_rejects_wrong_dim():
    with pytest.raises(EmbeddingDimError):
        to_pgvector([0.1, 0.2])


def test_parse_pgvector_list_and_text():
    assert parse_pgvector([0.5, 0.25]) == [0.5, 0.25]
    assert parse_pgvector("[0.5,0.25]") == [0.5, 0.25]
    assert parse_pgvector(None) == []


def test_schema_covers_memory_tables():
    blob = "\n".join(SCHEMA_STATEMENTS)
    assert "CREATE EXTENSION vector SCHEMA memories" in blob
    assert "DROP SCHEMA IF EXISTS public CASCADE" in blob
    assert "memories.agent_memories" in blob
    assert "caller_id" not in blob
    assert "cleaned_content" not in blob
    assert "ingested_by_name" in blob
    assert "public.memories" not in blob
    assert "staging.agent_memories" not in blob
    assert "embeddings.agent_memories" not in blob
    assert f"vector({EMBEDDING_DIM})" in blob
    assert "hnsw" in blob
    assert "agent_memories_taxonomy_check" in blob
    assert "agent_memories_category_check" not in blob
    assert "'episodic', 'semantic', 'procedural', 'sensory'" in blob
    assert "taxonomy VARCHAR(32) NOT NULL" in blob
    assert "taxonomy IS NULL" not in blob
    assert "category VARCHAR(255)" in blob
    assert "id UUID NOT NULL" in blob
    assert "title VARCHAR(1024) NOT NULL" in blob
    assert f"embedding vector({EMBEDDING_DIM}) NOT NULL" in blob
    assert "embeddings.skills" not in blob
    assert "state.agent_kv" not in blob
    assert "config.soul" not in blob
    reset = "\n".join(RETIRED_SCHEMA_RESET)
    assert "DROP SCHEMA IF EXISTS staging CASCADE" in reset
    assert "DROP SCHEMA IF EXISTS embeddings CASCADE" in reset


def test_search_uses_store_search_embeddings(monkeypatch):
    query_vec = [0.0] * EMBEDDING_DIM
    query_vec[0] = 1.0

    class _Store:
        def search_embeddings(
            self, source, query, limit, category=None, taxonomy=None, concept=None
        ):
            assert source == "agent_memories"
            assert query == query_vec
            assert limit == 3
            assert category is None
            assert taxonomy is None
            assert concept is None
            return [
                {
                    "id": "hit-1",
                    "source": source,
                    "content": "pricing notes",
                    "metadata": {"id": "h1"},
                    "score": 0.91,
                }
            ]

        def list_embeddings(self, source, *, limit=None):
            raise AssertionError("pgvector search must not list all embeddings")

    monkeypatch.setattr(
        "src.ai.memory.search.encode_texts", lambda texts: [query_vec]
    )
    monkeypatch.setattr("src.ai.memory.search.get_memory_store", lambda: _Store())
    body = search_memories("pricing", ["agent_memories"], 3)
    assert body["results"][0]["id"] == "hit-1"
    assert body["results"][0]["score"] == pytest.approx(0.91)


def test_readyz_postgres_requires_memories(client, monkeypatch):
    monkeypatch.setenv("MEMORY_BACKEND", "postgres")
    monkeypatch.setenv("LAKE_S3_ENDPOINT", "http://localhost:9000")
    monkeypatch.setenv("LAKE_S3_ACCESS_KEY", "test-access")
    monkeypatch.setenv("LAKE_S3_SECRET_KEY", "test-secret")
    monkeypatch.setenv("LAKE_S3_BUCKET", "dapp-private")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("VECTOR_DATABASE_URL", raising=False)
    from src.utils.lake_s3 import clear_lake_s3_cache
    from src.utils.db_clients import clear_vector_db_engine_cache

    clear_lake_s3_cache()
    clear_vector_db_engine_cache()
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    clear_lake_s3_cache()
    clear_vector_db_engine_cache()

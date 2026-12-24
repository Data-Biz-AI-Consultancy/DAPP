"""Memory helpers with a mocked embedder (no model download, no database)."""

from __future__ import annotations

import pytest

from src.ai.memory import embeddings
from src.ai.memory.errors import MemoryStoreError, UnknownSourceError
from src.ai.memory.ingest import _prepare_items, content_hash_for, ingest_memories
from src.ai.memory.sources import (
    MEMORY_SOURCES,
    normalize_sources,
    staging_metadata,
    staging_text,
)


def test_staging_text_prefers_cleaned_content():
    text = staging_text(
        {"title": "Hello", "cleaned_content": "body", "content": "raw"}
    )
    assert text == "Hello\n\nbody"


def test_staging_text_empty_row():
    assert staging_text({"title": "  ", "content": None, "cleaned_content": None}) == ""


def test_encode_empty_does_not_load_model(monkeypatch):
    def _boom():
        raise AssertionError("model loaded")

    monkeypatch.setattr(embeddings, "_load_model", _boom)
    assert embeddings.encode_texts([]) == []


def test_encode_uses_batch_cap(monkeypatch):
    monkeypatch.setenv("EMBEDDING_BATCH_SIZE", "64")

    class _Model:
        def encode(self, texts, **kwargs):
            assert kwargs["batch_size"] == 16
            assert kwargs["normalize_embeddings"] is True
            return [[0.1] * embeddings.EMBEDDING_DIM for _ in texts]

    monkeypatch.setattr(embeddings, "_load_model", lambda: _Model())
    embeddings.reset_embedder_state()
    rows = embeddings.encode_texts(["a"])
    assert len(rows) == 1
    assert len(rows[0]) == embeddings.EMBEDDING_DIM
    embeddings.reset_embedder_state()


def test_thread_and_idle_defaults(monkeypatch):
    monkeypatch.delenv("TORCH_NUM_THREADS", raising=False)
    monkeypatch.delenv("EMBEDDING_IDLE_UNLOAD_SEC", raising=False)
    assert embeddings.apply_thread_caps() == 4
    assert embeddings.idle_unload_seconds() == 900
    monkeypatch.setenv("EMBEDDING_IDLE_UNLOAD_SEC", "0")
    assert embeddings.idle_unload_seconds() == 0


def test_agent_memories_in_allowlist():
    assert MEMORY_SOURCES == ("agent_memories",)
    assert normalize_sources(None) == ["agent_memories"]
    with pytest.raises(UnknownSourceError):
        normalize_sources(["notion_pages"])
    with pytest.raises(UnknownSourceError):
        normalize_sources(["not_a_source"])


def test_content_hash_stable():
    assert content_hash_for("  hello  ", "ricc") == content_hash_for("hello", "ricc")
    assert content_hash_for("a", "ricc") != content_hash_for("b", "ricc")
    assert content_hash_for("same", "ricc") != content_hash_for("same", "jimmy")


def test_ingest_rejects_empty_items():
    with pytest.raises(MemoryStoreError, match="No valid memory"):
        ingest_memories(
            [{"title": "blank", "content": "  "}],
            ingested_by="ricc",
            ingested_by_name="Ricc the AI CTO",
        )


def test_ingest_requires_actor_fields():
    with pytest.raises(MemoryStoreError, match="ingested_by"):
        ingest_memories([{"title": "note", "content": "x"}])


def test_prepare_falls_back_when_item_actor_is_null():
    rows = _prepare_items(
        [{"title": "note", "content": "hi", "taxonomy": "semantic", "ingested_by": None, "ingested_by_name": None}],
        default_ingested_by="ricc",
        default_ingested_by_name="Ricc the AI CTO",
    )
    assert len(rows) == 1
    assert rows[0]["ingested_by"] == "ricc"
    assert rows[0]["ingested_by_name"] == "Ricc the AI CTO"
    assert rows[0]["content_hash"] == content_hash_for("hi", "ricc")


def test_prepare_item_actor_overrides_request_defaults():
    rows = _prepare_items(
        [
            {
                "title": "note",
                "content": "hi",
                "taxonomy": "semantic",
                "ingested_by": "jimmy",
                "ingested_by_name": "Jimmy",
            }
        ],
        default_ingested_by="ricc",
        default_ingested_by_name="Ricc the AI CTO",
    )
    assert rows[0]["ingested_by"] == "jimmy"
    assert rows[0]["ingested_by_name"] == "Jimmy"
    assert rows[0]["content_hash"] == content_hash_for("hi", "jimmy")


def test_prepare_rejects_oversized_content():
    with pytest.raises(MemoryStoreError, match="32"):
        _prepare_items(
            [{"title": "note", "content": "x" * 32_001}],
            default_ingested_by="ricc",
            default_ingested_by_name="Ricc the AI CTO",
        )


def test_staging_metadata_includes_actor_fields():
    meta = staging_metadata(
        "agent_memories",
        {
            "content_hash": "hash1",
            "id": "id1",
            "title": "Note",
            "ingested_by": "ricc",
            "ingested_by_name": "Ricc the AI CTO",
        },
    )
    assert meta["ingested_by"] == "ricc"
    assert meta["ingested_by_name"] == "Ricc the AI CTO"
    assert meta["content_hash"] == "hash1"
    assert meta["source"] == "agent_memories"


def test_staging_metadata_includes_taxonomy():
    meta = staging_metadata(
        "agent_memories",
        {
            "content_hash": "hash1",
            "id": "id1",
            "title": "Note",
            "category": "sales",
            "taxonomy": "semantic",
        },
    )
    assert meta["category"] == "sales"
    assert meta["taxonomy"] == "semantic"


def test_prepare_requires_title():
    with pytest.raises(MemoryStoreError, match="title is required"):
        _prepare_items(
            [{"content": "hi"}],
            default_ingested_by="ricc",
            default_ingested_by_name="Ricc the AI CTO",
        )


def test_prepare_generates_uuid_and_accepts_caller_uuid():
    generated = _prepare_items(
        [{"title": "note", "content": "hi", "taxonomy": "semantic"}],
        default_ingested_by="ricc",
        default_ingested_by_name="Ricc the AI CTO",
    )
    from uuid import UUID

    UUID(generated[0]["id"])
    caller = "123e4567-e89b-12d3-a456-426614174000"
    rows = _prepare_items(
        [{"id": caller, "title": "note", "content": "hi", "taxonomy": "semantic"}],
        default_ingested_by="ricc",
        default_ingested_by_name="Ricc the AI CTO",
    )
    assert rows[0]["id"] == caller


def test_prepare_rejects_non_uuid_id():
    with pytest.raises(MemoryStoreError, match="id must be a UUID"):
        _prepare_items(
            [{"id": "mem-1", "title": "note", "content": "hi", "taxonomy": "semantic"}],
            default_ingested_by="ricc",
            default_ingested_by_name="Ricc the AI CTO",
        )


def test_ingest_requires_embedding_flag():
    with pytest.raises(MemoryStoreError, match="embedding is required"):
        ingest_memories(
            [{"title": "note", "content": "hi"}],
            embed=False,
            ingested_by="ricc",
            ingested_by_name="Ricc the AI CTO",
        )


def test_prepare_keeps_freeform_category_and_normalizes_taxonomy():
    rows = _prepare_items(
        [{"title": "note", "content": "hi", "category": "Sales", "taxonomy": "Semantic"}],
        default_ingested_by="ricc",
        default_ingested_by_name="Ricc the AI CTO",
    )
    assert rows[0]["category"] == "Sales"
    assert rows[0]["taxonomy"] == "semantic"


def test_prepare_requires_taxonomy():
    from src.ai.memory.errors import UnknownTaxonomyError

    with pytest.raises(UnknownTaxonomyError, match="taxonomy is required"):
        _prepare_items(
            [{"title": "note", "content": "hi"}],
            default_ingested_by="ricc",
            default_ingested_by_name="Ricc the AI CTO",
        )


def test_prepare_rejects_unknown_taxonomy():
    from src.ai.memory.errors import UnknownTaxonomyError

    with pytest.raises(
        UnknownTaxonomyError,
        match="Allowed: episodic, semantic, procedural, sensory",
    ):
        _prepare_items(
            [{"title": "note", "content": "hi", "taxonomy": "sales"}],
            default_ingested_by="ricc",
            default_ingested_by_name="Ricc the AI CTO",
        )


def test_ingest_rejects_oversized_batch():
    items = [{"title": f"item {i}", "content": f"item {i}"} for i in range(51)]
    with pytest.raises(MemoryStoreError, match="At most 50"):
        ingest_memories(
            items,
            ingested_by="ricc",
            ingested_by_name="Ricc the AI CTO",
        )


def test_ingest_writes_embedding_and_keeps_original_content(monkeypatch):
    from src.ai.memory.lake_store import clear_memory_store_cache, get_memory_store

    vector = [0.0] * embeddings.EMBEDDING_DIM
    vector[0] = 1.0
    monkeypatch.setattr(
        "src.ai.memory.ingest.encode_texts", lambda texts: [list(vector) for _ in texts]
    )
    clear_memory_store_cache()
    result = ingest_memories(
        [
            {
                "title": "Pricing",
                "content": "enterprise notes",
                "category": "sales",
                "taxonomy": "semantic",
            }
        ],
        ingested_by="ricc",
        ingested_by_name="Ricc the AI CTO",
    )
    assert result["ingested"] == 1
    assert result["embedded"] == 1
    rows = get_memory_store().list_staging()
    assert rows[0]["content"] == "enterprise notes"
    assert rows[0]["taxonomy"] == "semantic"
    assert rows[0]["category"] == "sales"
    stored = get_memory_store().list_embeddings("agent_memories")
    assert stored[0]["embedding"][0] == pytest.approx(1.0)
    clear_memory_store_cache()


def test_search_filters_category_and_taxonomy(monkeypatch):
    from src.ai.memory.lake_store import clear_memory_store_cache, get_memory_store
    from src.ai.memory.search import search_memories

    query_vec = [0.0] * embeddings.EMBEDDING_DIM
    query_vec[0] = 1.0
    other = [0.0] * embeddings.EMBEDDING_DIM
    other[1] = 1.0
    monkeypatch.setattr(
        "src.ai.memory.search.encode_texts", lambda texts: [list(query_vec)]
    )
    clear_memory_store_cache()
    store = get_memory_store()
    store.put_staging(
        {
            "id": "a",
            "content_hash": "a",
            "title": "Pricing",
            "content": "pricing notes",
            "category": "sales",
            "taxonomy": "semantic",
        }
    )
    store.put_embedding(
        "agent_memories",
        {
            "id": "a",
            "content": "pricing notes",
            "category": "sales",
            "taxonomy": "semantic",
            "embedding": query_vec,
        },
    )
    store.put_staging(
        {
            "id": "b",
            "content_hash": "b",
            "title": "Standup",
            "content": "standup notes",
            "category": "ops",
            "taxonomy": "episodic",
        }
    )
    store.put_embedding(
        "agent_memories",
        {
            "id": "b",
            "content": "standup notes",
            "category": "ops",
            "taxonomy": "episodic",
            "embedding": other,
        },
    )
    hits = search_memories("pricing", ["agent_memories"], 5, "sales", "semantic")
    assert [row["id"] for row in hits["results"]] == ["a"]
    assert hits["results"][0]["taxonomy"] == "semantic"
    clear_memory_store_cache()


def test_get_memory_store_uses_postgres_backend(monkeypatch):
    from src.ai.memory.lake_store import clear_memory_store_cache, get_memory_store

    monkeypatch.setenv("MEMORY_BACKEND", "postgres")
    created = {}

    class _FakePg:
        def __init__(self):
            created["ok"] = True

    monkeypatch.setattr("src.ai.memory.pg_store.PostgresMemoryStore", _FakePg)
    clear_memory_store_cache()
    store = get_memory_store()
    assert created["ok"] is True
    assert isinstance(store, _FakePg)
    clear_memory_store_cache()


def test_memory_health_memory_backend():
    from src.ai.memory.health import memory_health

    body = memory_health()
    assert body["status"] == "ok"
    assert body["backend"] == "memory"


def test_memory_health_postgres_missing_url(monkeypatch):
    from src.ai.memory.health import memory_health
    from src.utils.db_clients import clear_vector_db_engine_cache

    monkeypatch.setenv("MEMORY_BACKEND", "postgres")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("VECTOR_DATABASE_URL", raising=False)
    clear_vector_db_engine_cache()
    body = memory_health()
    assert body["status"] == "not_ready"
    assert body["backend"] == "postgres"
    assert "postgresql://" not in str(body)
    clear_vector_db_engine_cache()


def test_memory_health_postgres_ok_and_degraded(monkeypatch):
    from src.ai.memory.health import memory_health, memory_ready
    from src.utils.db_clients import clear_vector_db_engine_cache

    class _Conn:
        def execute(self, *_args, **_kwargs):
            return None

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    class _Engine:
        def connect(self):
            return _Conn()

    monkeypatch.setenv("MEMORY_BACKEND", "postgres")
    monkeypatch.setattr("src.ai.memory.health.get_vector_db_engine", lambda: _Engine())
    monkeypatch.setattr("src.ai.memory.health.ensure_schema", lambda: None)
    monkeypatch.setattr("src.ai.memory.health.vector_extension_present", lambda: True)
    clear_vector_db_engine_cache()
    body = memory_health()
    assert body["status"] == "ok"
    assert body["backend"] == "postgres"
    assert memory_ready() == (True, None)

    monkeypatch.setattr("src.ai.memory.health.vector_extension_present", lambda: False)
    degraded = memory_health()
    assert degraded["status"] == "degraded"
    ready, reason = memory_ready()
    assert ready is False
    assert reason == "pgvector memories not ready"


def test_redact_strips_database_urls():
    from src.ai.memory.errors import UnknownTaxonomyError, redact

    assert "secret" not in redact("postgresql://dapp:secret@db/dapp failed")
    assert "[redacted]" in redact("postgresql://dapp:secret@db/dapp failed")
    assert issubclass(UnknownTaxonomyError, ValueError)

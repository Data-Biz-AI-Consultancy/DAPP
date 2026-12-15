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
            [{"content": "  "}],
            ingested_by="ricc",
            ingested_by_name="Ricc the AI CTO",
        )


def test_ingest_requires_actor_fields():
    with pytest.raises(MemoryStoreError, match="ingested_by"):
        ingest_memories([{"content": "x"}])


def test_prepare_falls_back_when_item_actor_is_null():
    rows = _prepare_items(
        [{"content": "hi", "ingested_by": None, "ingested_by_name": None}],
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
                "content": "hi",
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
            [{"content": "x" * 32_001}],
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


def test_ingest_rejects_oversized_batch():
    items = [{"content": f"item {i}"} for i in range(51)]
    with pytest.raises(MemoryStoreError, match="At most 50"):
        ingest_memories(
            items,
            ingested_by="ricc",
            ingested_by_name="Ricc the AI CTO",
        )


def test_memory_health_not_configured(monkeypatch):
    from src.ai.memory.health import memory_health
    from src.utils.lake_s3 import clear_lake_s3_cache

    monkeypatch.delenv("LAKE_S3_ENDPOINT", raising=False)
    monkeypatch.delenv("LAKE_S3_ACCESS_KEY", raising=False)
    monkeypatch.delenv("LAKE_S3_SECRET_KEY", raising=False)
    monkeypatch.delenv("LAKE_S3_BUCKET", raising=False)
    clear_lake_s3_cache()
    body = memory_health()
    assert body["status"] == "not_ready"
    assert body["lake"] == "not_configured"
    assert body["backend"] == "lake"
    clear_lake_s3_cache()


def test_memory_health_configured(monkeypatch):
    from src.ai.memory.health import memory_health
    from src.utils.lake_s3 import clear_lake_s3_cache

    monkeypatch.setenv("LAKE_S3_ENDPOINT", "http://localhost:9000")
    monkeypatch.setenv("LAKE_S3_ACCESS_KEY", "test-access")
    monkeypatch.setenv("LAKE_S3_SECRET_KEY", "test-secret")
    monkeypatch.setenv("LAKE_S3_BUCKET", "dapp-private")
    clear_lake_s3_cache()
    body = memory_health()
    assert body["status"] == "ok"
    assert body["lake"] == "configured"
    assert body["bucket"] == "dapp-private"
    assert body["backend"] == "lake"
    assert "secret" not in str(body).lower()
    clear_lake_s3_cache()

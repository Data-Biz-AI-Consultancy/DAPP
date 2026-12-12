"""Memory helpers with a mocked embedder (no model download, no database)."""

from __future__ import annotations

import threading

import pytest

from src.ai.memory import embeddings
from src.ai.memory.embed_job import _job_lock, run_embed_job
from src.ai.memory.errors import MemoryStoreError, UnknownSourceError
from src.ai.memory.ingest import _prepare_items, content_hash_for, ingest_memories
from src.ai.memory.llm import require_openai_api_key
from src.ai.memory.sources import (
    MEMORY_SOURCES,
    normalize_sources,
    pending_select_sql,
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


def test_embed_job_busy_when_lock_held():
    assert _job_lock.acquire(blocking=False)
    try:
        box: dict = {}

        def _call():
            box["result"] = run_embed_job(limit=1)

        worker = threading.Thread(target=_call)
        worker.start()
        worker.join(timeout=5)
        assert box["result"]["status"] == "busy"
    finally:
        _job_lock.release()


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


def test_pending_select_sql_selects_actor_columns():
    sql = pending_select_sql("agent_memories")
    assert "staging.agent_memories" in sql
    assert "s.ingested_by AS ingested_by" in sql
    assert "s.ingested_by_name AS ingested_by_name" in sql


def test_require_openai_api_key(monkeypatch):
    from src.ai.memory.errors import LlmNotConfiguredError

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(LlmNotConfiguredError):
        require_openai_api_key()
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    assert require_openai_api_key() == "sk-test"


def test_chat_json_parses_openai_response(monkeypatch):
    import sys
    from unittest.mock import MagicMock

    from src.ai.memory import llm

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-4o-mini")

    message = MagicMock()
    message.content = (
        '{"facts":[{"entity_name":"Acme","entity_type":"org",'
        '"fact_details":"x","confidence":0.9}]}'
    )
    choice = MagicMock()
    choice.message = message
    response = MagicMock()
    response.choices = [choice]
    client = MagicMock()
    client.chat.completions.create.return_value = response

    fake_openai = MagicMock()
    fake_openai.OpenAI.return_value = client
    monkeypatch.setitem(sys.modules, "openai", fake_openai)

    payload = llm.chat_json("system", "user text")

    assert payload["facts"][0]["entity_name"] == "Acme"
    client.chat.completions.create.assert_called_once()


def test_run_distill_job_writes_facts(monkeypatch):
    from unittest.mock import MagicMock, patch

    from src.ai.memory import distill

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")

    pending_row = {
        "content_hash": "hash1",
        "id": "id1",
        "title": "Note",
        "content": "Acme raised Series A",
        "cleaned_content": "Acme raised Series A",
        "category": None,
    }

    select_conn = MagicMock()
    select_conn.__enter__ = MagicMock(return_value=select_conn)
    select_conn.__exit__ = MagicMock(return_value=False)
    select_conn.execute.return_value.mappings.return_value = [pending_row]

    write_conn = MagicMock()
    write_conn.__enter__ = MagicMock(return_value=write_conn)
    write_conn.__exit__ = MagicMock(return_value=False)
    begin_ctx = MagicMock()
    begin_ctx.__enter__ = MagicMock(return_value=None)
    begin_ctx.__exit__ = MagicMock(return_value=False)
    write_conn.begin.return_value = begin_ctx

    engine = MagicMock()
    engine.connect.side_effect = [select_conn, write_conn]
    engine.dispose = MagicMock()

    with patch.object(distill, "get_vector_db_engine", return_value=engine):
        with patch.object(
            distill,
            "chat_json",
            return_value={
                "facts": [
                    {
                        "entity_name": "Acme",
                        "entity_type": "org",
                        "fact_details": "Raised Series A",
                        "confidence": 0.8,
                    }
                ]
            },
        ):
            result = distill.run_distill_job(sources=["agent_memories"], limit=5)

    assert result["status"] == "success"
    assert result["facts_written"] == 1
    assert result["rows_scanned"] == 1
    assert write_conn.execute.call_count >= 1


def test_run_episodic_job_writes_events(monkeypatch):
    from unittest.mock import MagicMock, patch

    from src.ai.memory import episodic

    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")

    pending_row = {
        "content_hash": "hash2",
        "id": "id2",
        "title": None,
        "content": "Met Alice on Tuesday",
        "cleaned_content": "Met Alice on Tuesday",
        "category": None,
    }

    select_conn = MagicMock()
    select_conn.__enter__ = MagicMock(return_value=select_conn)
    select_conn.__exit__ = MagicMock(return_value=False)
    select_conn.execute.return_value.mappings.return_value = [pending_row]

    write_conn = MagicMock()
    write_conn.__enter__ = MagicMock(return_value=write_conn)
    write_conn.__exit__ = MagicMock(return_value=False)
    begin_ctx = MagicMock()
    begin_ctx.__enter__ = MagicMock(return_value=None)
    begin_ctx.__exit__ = MagicMock(return_value=False)
    write_conn.begin.return_value = begin_ctx

    engine = MagicMock()
    # One select pass over sources, then one write connection per row.
    engine.connect.side_effect = [select_conn, write_conn]
    engine.dispose = MagicMock()

    with patch.object(episodic, "get_vector_db_engine", return_value=engine):
        with patch.object(
            episodic,
            "chat_json",
            return_value={
                "events": [
                    {
                        "event_name": "Meeting",
                        "event_description": "Met Alice",
                        "event_timestamp": None,
                        "actors": ["Alice"],
                        "outcome": None,
                    }
                ]
            },
        ):
            result = episodic.run_episodic_job(sources=["agent_memories"], limit=5)

    assert result["status"] == "success"
    assert result["events_written"] == 1
    assert result["rows_scanned"] == 1


def test_ingest_rejects_oversized_batch():
    items = [{"content": f"item {i}"} for i in range(51)]
    with pytest.raises(MemoryStoreError, match="At most 50"):
        ingest_memories(
            items,
            ingested_by="ricc",
            ingested_by_name="Ricc the AI CTO",
        )

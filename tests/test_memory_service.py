"""Memory helpers with a mocked embedder (no model download, no database)."""

from __future__ import annotations

import threading

from src.ai.memory import embeddings
from src.ai.memory.embed_job import _job_lock, run_embed_job
from src.ai.memory.sources import staging_text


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

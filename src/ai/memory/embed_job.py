"""Embed pending m_staging rows into the matching m_embeddings tables."""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from typing import Mapping

from sqlalchemy import text

from src.ai.memory.embeddings import encode_texts, to_pgvector
from src.ai.memory.errors import EmbeddingDimError, MemoryStoreError
from src.ai.memory.sources import (
    MEMORY_SOURCES,
    pending_select_sql,
    staging_metadata,
    staging_text,
)
from src.utils.db_clients import get_vector_db_engine

logger = logging.getLogger("dapp.memory.embed")

_HARD_ROW_CAP = 200
_job_lock = threading.Lock()


def row_limit(override: int | None = None) -> int:
    raw = os_row_limit()
    if override is None:
        return raw
    try:
        requested = int(override)
    except (TypeError, ValueError):
        return raw
    return max(1, min(requested, raw))


def os_row_limit() -> int:
    raw = (
        os.getenv("EMBEDDING_MAX_ROWS")
        or os.getenv("EMBEDDING_ROW_LIMIT")
        or "200"
    ).strip() or "200"
    try:
        configured = int(raw)
    except ValueError:
        configured = _HARD_ROW_CAP
    return max(1, min(configured, _HARD_ROW_CAP))


def run_embed_job(limit: int | None = None) -> dict:
    """Embed up to ``limit`` pending rows. Overlapping calls return busy."""
    capped = row_limit(limit)
    if not _job_lock.acquire(blocking=False):
        return {
            "status": "busy",
            "detail": "An embed job is already running.",
            "embedded": {source: 0 for source in MEMORY_SOURCES},
            "skipped_empty": 0,
            "duration_seconds": 0.0,
            "limit": capped,
        }
    started = time.perf_counter()
    engine = None
    try:
        engine = get_vector_db_engine()
        with engine.connect() as conn:
            pending = _select_pending(conn, capped)
        embedded, skipped_empty = _encode_and_write(engine, pending)
        total = sum(embedded.values())
        return {
            "status": "success",
            "detail": f"Embedded {total} rows.",
            "embedded": embedded,
            "skipped_empty": skipped_empty,
            "duration_seconds": round(time.perf_counter() - started, 3),
            "limit": capped,
        }
    except (MemoryStoreError, EmbeddingDimError):
        raise
    except Exception as exc:
        logger.warning("embed job failed: %s", type(exc).__name__)
        raise MemoryStoreError("Memory embed job failed") from exc
    finally:
        _job_lock.release()
        if engine is not None:
            engine.dispose()


def _select_pending(conn, capped: int) -> dict[str, list[Mapping]]:
    remaining = capped
    pending: dict[str, list[Mapping]] = {source: [] for source in MEMORY_SOURCES}
    for source in MEMORY_SOURCES:
        if remaining <= 0:
            break
        rows = conn.execute(
            text(pending_select_sql(source)),
            {"limit": remaining},
        ).mappings()
        found = [dict(row) for row in rows]
        pending[source] = found
        remaining -= len(found)
    return pending


def _encode_and_write(engine, pending: dict[str, list[Mapping]]) -> tuple[dict[str, int], int]:
    embedded = {source: 0 for source in MEMORY_SOURCES}
    skipped_empty = 0
    docs: list[tuple[str, Mapping, str]] = []
    empties: list[tuple[str, str]] = []
    for source, rows in pending.items():
        for row in rows:
            content_hash = str(row.get("content_hash") or "")
            if not content_hash:
                continue
            text_value = staging_text(row)
            if not text_value:
                empties.append((source, content_hash))
                continue
            docs.append((source, row, text_value))

    vectors = encode_texts([item[2] for item in docs]) if docs else []
    if len(vectors) != len(docs):
        raise MemoryStoreError("Embedder returned an unexpected number of vectors")

    with engine.connect() as conn:
        with conn.begin():
            for (source, content_hash) in empties:
                _mark_processed(conn, source, content_hash)
                skipped_empty += 1
            for (source, row, text_value), vector in zip(docs, vectors):
                content_hash = str(row.get("content_hash") or "")
                _upsert_embedding(conn, source, content_hash, text_value, row, vector)
                _mark_processed(conn, source, content_hash)
                embedded[source] += 1
    return embedded, skipped_empty


def _upsert_embedding(conn, source: str, content_hash: str, content: str, row: Mapping, vector: list[float]) -> None:
    if source not in MEMORY_SOURCES:
        raise MemoryStoreError("Refusing to write an unknown embedding table")
    statement = text(
        f"""
        INSERT INTO m_embeddings.{source} (id, content, metadata, embedding)
        VALUES (
            :id,
            :content,
            CAST(:metadata AS jsonb),
            CAST(:embedding AS extensions.vector)
        )
        ON CONFLICT (id) DO UPDATE SET
            content = EXCLUDED.content,
            metadata = EXCLUDED.metadata,
            embedding = EXCLUDED.embedding
        """
    )
    conn.execute(
        statement,
        {
            "id": content_hash,
            "content": content,
            "metadata": json.dumps(staging_metadata(source, row)),
            "embedding": to_pgvector(vector),
        },
    )


def _mark_processed(conn, source: str, content_hash: str) -> None:
    if source not in MEMORY_SOURCES:
        raise MemoryStoreError("Refusing to update an unknown staging table")
    conn.execute(
        text(
            f"""
            UPDATE m_staging.{source}
            SET processed = 1
            WHERE content_hash = :content_hash
            """
        ),
        {"content_hash": content_hash},
    )

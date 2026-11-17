"""Cosine similarity search over m_embeddings."""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import text

from src.ai.memory.embeddings import encode_texts, to_pgvector
from src.ai.memory.errors import MemoryStoreError, UnknownSourceError
from src.ai.memory.sources import normalize_sources
from src.utils.db_clients import get_vector_db_engine

logger = logging.getLogger("dapp.memory.search")

_SEARCH_MAX = 50


def search_memories(query: str, sources: list[str] | None = None, limit: int = 8) -> dict:
    """Embed ``query`` and return the closest rows across the requested sources."""
    chosen = normalize_sources(sources)
    capped = _clamp_limit(limit)
    query_text = (query or "").strip()
    if not query_text:
        raise MemoryStoreError("Query is empty")
    try:
        vector = encode_texts([query_text])[0]
        literal = to_pgvector(vector)
    except MemoryStoreError:
        raise
    except Exception as exc:
        logger.warning("query embed failed: %s", type(exc).__name__)
        raise MemoryStoreError("Memory search failed") from exc

    engine = get_vector_db_engine()
    hits: list[dict[str, Any]] = []
    try:
        with engine.connect() as conn:
            for source in chosen:
                hits.extend(_query_source(conn, source, literal, capped))
    except UnknownSourceError:
        raise
    except Exception as exc:
        logger.warning("vector search failed: %s", type(exc).__name__)
        raise MemoryStoreError("Memory search failed") from exc
    finally:
        engine.dispose()

    hits.sort(key=lambda item: (-float(item["score"]), str(item["id"])))
    return {
        "status": "success",
        "query": query_text,
        "results": hits[:capped],
    }


def _clamp_limit(limit: int) -> int:
    try:
        value = int(limit)
    except (TypeError, ValueError):
        return 8
    return max(1, min(value, _SEARCH_MAX))


def _query_source(conn, source: str, literal: str, limit: int) -> list[dict[str, Any]]:
    # ``source`` is allowlisted by normalize_sources before this is called.
    chosen = normalize_sources([source])[0]
    statement = text(
        f"""
        SELECT
            id,
            content,
            metadata,
            (1 - (embedding <=> CAST(:query_vec AS extensions.vector))) AS score
        FROM m_embeddings.{chosen}
        WHERE embedding IS NOT NULL
        ORDER BY embedding <=> CAST(:query_vec AS extensions.vector)
        LIMIT :limit
        """
    )
    rows = conn.execute(
        statement,
        {"query_vec": literal, "limit": limit},
    ).mappings()
    hits: list[dict[str, Any]] = []
    for row in rows:
        metadata = row.get("metadata") or {}
        if not isinstance(metadata, dict):
            metadata = {"value": str(metadata)}
        score = row.get("score")
        hits.append(
            {
                "id": str(row.get("id") or ""),
                "source": chosen,
                "content": None if row.get("content") is None else str(row.get("content")),
                "metadata": metadata,
                "score": float(score) if score is not None else 0.0,
            }
        )
    return hits

"""Cosine similarity search over lake embedding objects (DuckDB / Python)."""

from __future__ import annotations

import logging
from typing import Any

from src.ai.memory.embeddings import encode_texts
from src.ai.memory.errors import MemoryStoreError, UnknownSourceError
from src.ai.memory.lake_store import get_memory_store
from src.ai.memory.sources import normalize_sources
from src.ai.search.cosine import duckdb_cosine_over_json_objects
from src.lake.errors import LakeNotConfiguredError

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
    except MemoryStoreError:
        raise
    except Exception as exc:
        logger.warning("query embed failed: %s", type(exc).__name__)
        raise MemoryStoreError("Memory search failed") from exc

    store = get_memory_store()
    rows: list[dict[str, Any]] = []
    try:
        for source in chosen:
            for row in store.list_embeddings(source):
                entry = dict(row)
                entry.setdefault("source", source)
                rows.append(entry)
        ranked = duckdb_cosine_over_json_objects(
            objects=rows, query=vector, limit=capped
        )
    except (UnknownSourceError, LakeNotConfiguredError):
        raise
    except Exception as exc:
        logger.warning("vector search failed: %s", type(exc).__name__)
        raise MemoryStoreError("Memory search failed") from exc

    hits: list[dict[str, Any]] = []
    for row in ranked:
        metadata = row.get("metadata") or {}
        if not isinstance(metadata, dict):
            metadata = {"value": str(metadata)}
        hits.append(
            {
                "id": str(row.get("id") or ""),
                "source": str(row.get("source") or chosen[0]),
                "content": None if row.get("content") is None else str(row.get("content")),
                "metadata": metadata,
                "score": float(row.get("score") or 0.0),
            }
        )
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

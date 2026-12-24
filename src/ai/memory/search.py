"""Cosine similarity search over memory embeddings (pgvector; in-process for tests)."""

from __future__ import annotations

import logging
from typing import Any

from src.ai.memory.embeddings import encode_texts
from src.ai.memory.errors import MemoryStoreError, UnknownSourceError, UnknownTaxonomyError
from src.ai.memory.lake_store import get_memory_store
from src.ai.memory.sources import normalize_sources
from src.ai.memory.taxonomy import normalize_category, normalize_taxonomy
from src.ai.ontology.resolve import grounding_for_search
from src.ai.search.cosine import duckdb_cosine_over_json_objects
from src.lake.errors import LakeNotConfiguredError

logger = logging.getLogger("dapp.memory.search")

_SEARCH_MAX = 50


def search_memories(
    query: str,
    sources: list[str] | None = None,
    limit: int = 8,
    category: str | None = None,
    taxonomy: str | None = None,
    concept: str | None = None,
) -> dict:
    """Embed ``query`` and return the closest rows across the requested sources."""
    chosen = normalize_sources(sources)
    chosen_category = normalize_category(category)
    chosen_taxonomy = normalize_taxonomy(taxonomy)
    chosen_concept = (concept or "").strip() or None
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
    try:
        ranked = _rank(
            store,
            chosen,
            vector,
            capped,
            chosen_category,
            chosen_taxonomy,
            chosen_concept,
        )
    except (
        UnknownSourceError,
        UnknownTaxonomyError,
        LakeNotConfiguredError,
        MemoryStoreError,
    ):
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
                "category": row.get("category"),
                "taxonomy": row.get("taxonomy"),
                "ontology_concepts": list(row.get("ontology_concepts") or []),
                "metadata": metadata,
                "score": float(row.get("score") or 0.0),
            }
        )
    return {
        "status": "success",
        "query": query_text,
        "grounding": grounding_for_search(query_text),
        "results": hits[:capped],
    }


def _rank(
    store,
    sources: list[str],
    vector: list[float],
    limit: int,
    category: str | None = None,
    taxonomy: str | None = None,
    concept: str | None = None,
) -> list[dict[str, Any]]:
    search_fn = getattr(store, "search_embeddings", None)
    if callable(search_fn):
        hits: list[dict[str, Any]] = []
        for source in sources:
            hits.extend(
                search_fn(
                    source,
                    vector,
                    limit,
                    category=category,
                    taxonomy=taxonomy,
                    concept=concept,
                )
            )
        hits.sort(
            key=lambda item: (
                -float(item.get("score") or 0.0),
                str(item.get("id") or ""),
            )
        )
        return hits[:limit]

    rows: list[dict[str, Any]] = []
    for source in sources:
        for row in store.list_embeddings(source):
            if category and row.get("category") != category:
                continue
            if taxonomy and row.get("taxonomy") != taxonomy:
                continue
            if concept and not _has_concept(row.get("ontology_concepts"), concept):
                continue
            entry = dict(row)
            entry.setdefault("source", source)
            rows.append(entry)
    return duckdb_cosine_over_json_objects(objects=rows, query=vector, limit=limit)


def _has_concept(values: Any, concept: str) -> bool:
    wanted = concept.strip().lower()
    if not wanted:
        return True
    if not isinstance(values, list):
        return False
    return any(str(item).strip().lower() == wanted for item in values)


def _clamp_limit(limit: int) -> int:
    try:
        value = int(limit)
    except (TypeError, ValueError):
        return 8
    return max(1, min(value, _SEARCH_MAX))

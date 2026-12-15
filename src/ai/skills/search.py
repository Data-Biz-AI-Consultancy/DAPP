"""Cosine similarity search over lake skill embeddings."""

from __future__ import annotations

import logging
from typing import Any, Optional

from src.ai.memory.embeddings import encode_texts
from src.ai.search.cosine import duckdb_cosine_over_json_objects
from src.ai.skills.errors import SkillsStoreError
from src.ai.skills.index import list_skill_embeddings

logger = logging.getLogger("dapp.skills.search")

_SEARCH_MAX = 50
_DEFAULT_LIMIT = 8


def search_skills(query: str, limit: int = _DEFAULT_LIMIT) -> dict[str, Any]:
    """Embed ``query`` and return closest skill packages (name/description/score)."""
    query_text = (query or "").strip()
    if not query_text:
        raise SkillsStoreError("Query is empty")
    capped = _clamp_limit(limit)
    try:
        vector = encode_texts([query_text])[0]
    except SkillsStoreError:
        raise
    except Exception as exc:
        logger.warning("skill search embed failed: %s", type(exc).__name__)
        raise SkillsStoreError("Skill search failed") from exc

    try:
        rows = list_skill_embeddings()
        ranked = duckdb_cosine_over_json_objects(
            objects=rows, query=vector, limit=capped
        )
    except SkillsStoreError:
        raise
    except Exception as exc:
        logger.warning("skill vector search failed: %s", type(exc).__name__)
        raise SkillsStoreError("Skill search failed") from exc

    results = [_hit_from_row(row) for row in ranked]
    return {
        "status": "success",
        "query": query_text,
        "results": results,
    }


def _clamp_limit(limit: int) -> int:
    try:
        value = int(limit)
    except (TypeError, ValueError):
        return _DEFAULT_LIMIT
    return max(1, min(value, _SEARCH_MAX))


def _hit_from_row(row: Any) -> dict[str, Any]:
    metadata = row.get("metadata") or {}
    if not isinstance(metadata, dict):
        metadata = {}
    description: Optional[str] = None
    raw_desc = metadata.get("description")
    if raw_desc is not None:
        description = str(raw_desc)
    score = row.get("score")
    name = str(row.get("name") or row.get("id") or "")
    return {
        "name": name,
        "description": description,
        "score": float(score) if score is not None else 0.0,
    }

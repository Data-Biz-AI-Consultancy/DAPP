"""Cosine similarity search over embeddings.skills."""

from __future__ import annotations

import logging
from typing import Any, Optional

from sqlalchemy import text

from src.ai.memory.embeddings import encode_texts, to_pgvector
from src.ai.skills.errors import SkillsStoreError
from src.utils.db_clients import get_vector_db_engine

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
        literal = to_pgvector(vector)
    except SkillsStoreError:
        raise
    except Exception as exc:
        logger.warning("skill search embed failed: %s", type(exc).__name__)
        raise SkillsStoreError("Skill search failed") from exc

    engine = get_vector_db_engine()
    try:
        with engine.connect() as conn:
            rows = conn.execute(
                text(
                    """
                    SELECT
                        name,
                        metadata,
                        (1 - (embedding <=> CAST(:query_vec AS extensions.vector))) AS score
                    FROM embeddings.skills
                    WHERE embedding IS NOT NULL
                    ORDER BY embedding <=> CAST(:query_vec AS extensions.vector)
                    LIMIT :limit
                    """
                ),
                {"query_vec": literal, "limit": capped},
            ).mappings()
            results = [_hit_from_row(row) for row in rows]
    except SkillsStoreError:
        raise
    except Exception as exc:
        logger.warning("skill vector search failed: %s", type(exc).__name__)
        raise SkillsStoreError("Skill search failed") from exc
    finally:
        engine.dispose()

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
    return {
        "name": str(row.get("name") or ""),
        "description": description,
        "score": float(score) if score is not None else 0.0,
    }

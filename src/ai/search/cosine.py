"""Cosine similarity helpers (unit vectors → dot product).

In-process ranking over already-loaded lake embedding objects. DuckDB remains
the lake SQL engine for ``POST /lake/query`` / S3 globs; Hermes-scale search
loads embedding JSON then ranks here (avoids fragile DuckDB JSON UDFs in tests).
"""

from __future__ import annotations

import math
from typing import Any, Iterable, Sequence


def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    """Cosine similarity; assumes equal length (prefer unit-normalized vectors)."""
    if len(a) != len(b) or not a:
        return 0.0
    dot = 0.0
    na = 0.0
    nb = 0.0
    for x, y in zip(a, b):
        fx = float(x)
        fy = float(y)
        dot += fx * fy
        na += fx * fx
        nb += fy * fy
    if na <= 0.0 or nb <= 0.0:
        return 0.0
    return dot / (math.sqrt(na) * math.sqrt(nb))


def cosine_rank(
    query: Sequence[float],
    rows: Iterable[dict[str, Any]],
    *,
    limit: int = 8,
    embedding_key: str = "embedding",
) -> list[dict[str, Any]]:
    """Rank rows by cosine similarity to ``query``; attach ``score``."""
    scored: list[dict[str, Any]] = []
    for row in rows:
        embedding = row.get(embedding_key)
        if not isinstance(embedding, (list, tuple)) or not embedding:
            continue
        score = cosine_similarity(query, embedding)
        hit = dict(row)
        hit["score"] = float(score)
        scored.append(hit)
    scored.sort(key=lambda item: (-float(item["score"]), str(item.get("id") or "")))
    return scored[: max(1, int(limit))]


def duckdb_cosine_over_json_objects(
    *,
    objects: list[dict[str, Any]],
    query: Sequence[float],
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Rank embedding objects (name kept for call sites; uses in-process cosine)."""
    return cosine_rank(query, objects, limit=limit)

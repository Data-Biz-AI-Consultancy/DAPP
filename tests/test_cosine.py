"""Unit tests for in-process cosine ranking over lake embedding objects."""

from __future__ import annotations

import pytest

from src.ai.search.cosine import (
    cosine_rank,
    cosine_similarity,
    duckdb_cosine_over_json_objects,
)


def test_cosine_similarity_identical_unit_vectors():
    v = [1.0, 0.0, 0.0]
    assert cosine_similarity(v, v) == pytest.approx(1.0)


def test_cosine_similarity_orthogonal_and_mismatch():
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)
    assert cosine_similarity([1.0], [1.0, 0.0]) == 0.0
    assert cosine_similarity([], []) == 0.0
    assert cosine_similarity([0.0, 0.0], [1.0, 0.0]) == 0.0


def test_cosine_rank_orders_and_limits():
    query = [1.0, 0.0]
    rows = [
        {"id": "b", "embedding": [0.0, 1.0]},
        {"id": "a", "embedding": [1.0, 0.0]},
        {"id": "skip", "embedding": None},
        {"id": "empty", "embedding": []},
    ]
    ranked = cosine_rank(query, rows, limit=2)
    assert [r["id"] for r in ranked] == ["a", "b"]
    assert ranked[0]["score"] == pytest.approx(1.0)
    assert ranked[1]["score"] == pytest.approx(0.0)


def test_duckdb_cosine_over_json_objects_delegates():
    query = [0.0, 1.0]
    objects = [
        {"name": "low", "embedding": [1.0, 0.0]},
        {"name": "high", "embedding": [0.0, 1.0]},
    ]
    hits = duckdb_cosine_over_json_objects(objects=objects, query=query, limit=1)
    assert len(hits) == 1
    assert hits[0]["name"] == "high"
    assert hits[0]["score"] == pytest.approx(1.0)

"""Knowledge Explorer map, memory detail, and neighbors."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import numpy as np
import pytest

from src.ai.memory.cluster import choose_k, kmeans_labels, pca_2d
from src.ai.memory.embeddings import EMBEDDING_DIM
from src.ai.memory.explore import knowledge_map, primary_type
from src.ai.memory.ingest import ingest_memories
from src.ai.memory.lake_store import clear_memory_store_cache


def _vector(axis: int, scale: float = 1.0) -> list[float]:
    values = [0.0] * EMBEDDING_DIM
    values[axis] = scale
    return values


def _ingest(monkeypatch, items: list[dict], axes: list[int]) -> None:
    vectors = [_vector(axis) for axis in axes]

    def _encode(texts):
        assert len(texts) == len(vectors)
        return [list(item) for item in vectors]

    monkeypatch.setattr("src.ai.memory.ingest.encode_texts", _encode)
    ingest_memories(
        items,
        ingested_by="ricc",
        ingested_by_name="Ricc the AI CTO",
    )


def test_kmeans_and_pca_are_deterministic():
    matrix = np.array(
        [
            [1.0, 0.0, 0.0],
            [0.9, 0.1, 0.0],
            [0.0, 1.0, 0.0],
            [0.1, 0.9, 0.0],
        ],
        dtype=np.float64,
    )
    first = kmeans_labels(matrix, 2)
    second = kmeans_labels(matrix, 2)
    assert list(first) == list(second)
    assert choose_k(1) == 1
    coords_a = pca_2d(matrix)
    coords_b = pca_2d(matrix)
    assert coords_a.shape == (4, 2)
    assert np.allclose(coords_a, coords_b)


def test_primary_type_prefers_ontology_tag():
    assert primary_type({"ontology_concepts": ["Customer"], "category": "sales"}) == "Customer"
    assert primary_type({"ontology_concepts": [], "category": "sales"}) == "sales"
    assert primary_type({}) == "Untagged"


def test_knowledge_map_omits_embeddings(monkeypatch):
    clear_memory_store_cache()
    _ingest(
        monkeypatch,
        [
            {
                "id": str(uuid4()),
                "title": "Acme buyer",
                "content": "Acme buys annually",
                "category": "sales",
                "taxonomy": "semantic",
                "ontology_concepts": ["Customer"],
            },
            {
                "id": str(uuid4()),
                "title": "Standup",
                "content": "discussed launch",
                "taxonomy": "episodic",
            },
        ],
        [0, 1],
    )
    payload = knowledge_map()
    dumped = str(payload)
    assert "embedding" not in dumped
    assert payload["memory_count"] == 2
    assert payload["domains"]
    memory = payload["domains"][0]["subdomains"][0]["types"][0]["memories"][0]
    assert "title" in memory
    assert "embedding" not in memory
    clear_memory_store_cache()


def test_explorer_routes_require_auth(client, api_key):
    assert client.get("/memory/knowledge-map").status_code == 401
    memory_id = str(uuid4())
    assert client.get(f"/memory/{memory_id}").status_code == 401
    assert client.get(f"/memory/{memory_id}/neighbors").status_code == 401


def test_explorer_routes_round_trip(client, auth_headers, monkeypatch):
    first = str(uuid4())
    second = str(uuid4())
    _ingest(
        monkeypatch,
        [
            {
                "id": first,
                "title": "Acme buyer",
                "content": "Acme buys annually",
                "category": "sales",
                "taxonomy": "semantic",
                "ontology_concepts": ["Customer"],
            },
            {
                "id": second,
                "title": "Acme renewal",
                "content": "Acme renews in March",
                "category": "sales",
                "taxonomy": "semantic",
                "ontology_concepts": ["Customer"],
            },
        ],
        [0, 0],
    )
    mapped = client.get("/memory/knowledge-map", headers=auth_headers)
    assert mapped.status_code == 200
    body = mapped.json()
    assert body["memory_count"] == 2
    assert "embedding" not in str(body)

    detail = client.get(f"/memory/{first}", headers=auth_headers)
    assert detail.status_code == 200
    row = detail.json()
    assert row["title"] == "Acme buyer"
    assert row["primary_type"] == "Customer"
    assert "embedding" not in row

    missing = client.get(f"/memory/{uuid4()}", headers=auth_headers)
    assert missing.status_code == 404

    neighbors = client.get(f"/memory/{first}/neighbors", headers=auth_headers)
    assert neighbors.status_code == 200
    related = neighbors.json()
    neighbor_ids = {item["id"] for item in related["neighbors"]}
    shared_ids = {item["id"] for item in related["shared_concepts"]}
    assert second in neighbor_ids or second in shared_ids
    assert "embedding" not in str(related)

    bad_tax = client.get(
        "/memory/knowledge-map",
        headers=auth_headers,
        params={"taxonomy": "sales"},
    )
    assert bad_tax.status_code == 400


def test_face_shell_when_built(client):
    index = Path(__file__).resolve().parents[1] / "face" / "dist" / "index.html"
    if not index.is_file():
        pytest.skip("face/dist is not built")
    response = client.get("/face/")
    assert response.status_code == 200
    assert "Knowledge Explorer" in response.text
    redirected = client.get("/face", follow_redirects=False)
    assert redirected.status_code in {200, 307, 308}

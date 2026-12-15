"""Memory / AI routes."""

from unittest.mock import patch


def test_memory_routes_require_auth(client, api_key):
    response = client.post(
        "/memory/ingest",
        json={
            "ingested_by": "ricc",
            "ingested_by_name": "Ricc the AI CTO",
            "items": [{"content": "hi"}],
        },
    )
    assert response.status_code == 401
    response = client.get("/memory/search", params={"query": "hello"})
    assert response.status_code == 401
    response = client.get("/memory/export")
    assert response.status_code == 401


def test_memory_ingest_runs(client, auth_headers):
    payload = {
        "status": "success",
        "detail": "Ingested 1 memories, embedded 1.",
        "ingested": 1,
        "embedded": 1,
        "duration_seconds": 0.01,
    }
    with patch("src.api.routes.memory.ingest_memories", return_value=payload) as mocked:
        response = client.post(
            "/memory/ingest",
            headers=auth_headers,
            json={
                "ingested_by": "ricc",
                "ingested_by_name": "Ricc the AI CTO",
                "items": [{"content": "Agent learned X", "title": "note"}],
            },
        )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["ingested"] == 1
    assert body["embedded"] == 1
    mocked.assert_called_once()
    args, kwargs = mocked.call_args
    assert args[0][0]["content"] == "Agent learned X"
    assert args[1] is True
    assert kwargs["ingested_by"] == "ricc"
    assert kwargs["ingested_by_name"] == "Ricc the AI CTO"


def test_memory_ingest_validation(client, auth_headers):
    response = client.post(
        "/memory/ingest",
        headers=auth_headers,
        json={"items": []},
    )
    assert response.status_code == 422


def test_memory_ingest_requires_actor(client, auth_headers):
    response = client.post(
        "/memory/ingest",
        headers=auth_headers,
        json={"items": [{"content": "missing actor"}]},
    )
    assert response.status_code == 422


def test_removed_memory_job_routes_are_gone(client, auth_headers):
    for path in ("/memory/embed", "/memory/distill", "/memory/episodic"):
        response = client.post(path, headers=auth_headers)
        assert response.status_code == 404, path


def test_memory_search_returns_hits(client, auth_headers):
    hits = [
        {
            "id": "abc",
            "source": "agent_memories",
            "content": "pricing notes",
            "metadata": {"id": "hash"},
            "score": 0.91,
        }
    ]
    with patch(
        "src.api.routes.memory.search_memories",
        return_value={"status": "success", "query": "pricing", "results": hits},
    ) as mocked:
        response = client.get(
            "/memory/search",
            headers=auth_headers,
            params={"query": "pricing", "limit": 3, "sources": ["agent_memories"]},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["results"][0]["id"] == "abc"
    assert body["results"][0]["score"] == 0.91
    mocked.assert_called_once_with("pricing", ["agent_memories"], 3)


def test_memory_search_defaults_sources_and_limit(client, auth_headers):
    with patch(
        "src.api.routes.memory.search_memories",
        return_value={"status": "success", "query": "x", "results": []},
    ) as mocked:
        response = client.get(
            "/memory/search",
            headers=auth_headers,
            params={"query": "x"},
        )
    assert response.status_code == 200
    mocked.assert_called_once_with("x", ["agent_memories"], 8)


def test_memory_search_unknown_source(client, auth_headers):
    from src.ai.memory.errors import UnknownSourceError

    with patch(
        "src.api.routes.memory.search_memories",
        side_effect=UnknownSourceError("Unknown memory source(s): notion_pages"),
    ):
        response = client.get(
            "/memory/search",
            headers=auth_headers,
            params={"query": "x", "sources": ["notion_pages"]},
        )
    assert response.status_code == 400


def test_memory_search_validation(client, auth_headers):
    response = client.get(
        "/memory/search",
        headers=auth_headers,
        params={"query": ""},
    )
    assert response.status_code == 422


def test_memory_search_rejects_post(client, auth_headers):
    response = client.post(
        "/memory/search",
        headers=auth_headers,
        json={"query": "hello"},
    )
    assert response.status_code == 405

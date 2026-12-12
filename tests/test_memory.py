"""Memory / AI routes."""

from unittest.mock import patch


def test_memory_routes_require_auth(client, api_key):
    for path, kwargs in (
        ("/memory/ingest", {"json": {"items": [{"content": "hi"}]}}),
        ("/memory/embed", {}),
        ("/memory/distill", {}),
        ("/memory/episodic", {}),
        ("/memory/search", {"json": {"query": "hello"}}),
    ):
        response = client.post(path, **kwargs)
        assert response.status_code == 401, path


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
            json={"items": [{"content": "Agent learned X", "title": "note"}]},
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


def test_memory_ingest_validation(client, auth_headers):
    response = client.post(
        "/memory/ingest",
        headers=auth_headers,
        json={"items": []},
    )
    assert response.status_code == 422


def test_memory_embed_runs_job(client, auth_headers):
    payload = {
        "status": "success",
        "detail": "Embedded 2 rows.",
        "embedded": {
            "notion_pages": 2,
            "substack_posts": 0,
            "linkedin_posts": 0,
            "agent_memories": 0,
        },
        "skipped_empty": 1,
        "duration_seconds": 0.01,
        "limit": 200,
    }
    with patch("src.api.routes.memory.run_embed_job", return_value=payload) as mocked:
        response = client.post("/memory/embed", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["embedded"]["notion_pages"] == 2
    mocked.assert_called_once()


def test_memory_embed_busy(client, auth_headers):
    payload = {
        "status": "busy",
        "detail": "An embed job is already running.",
        "embedded": {
            "notion_pages": 0,
            "substack_posts": 0,
            "linkedin_posts": 0,
            "agent_memories": 0,
        },
        "skipped_empty": 0,
        "duration_seconds": 0.0,
        "limit": 200,
    }
    with patch("src.api.routes.memory.run_embed_job", return_value=payload):
        response = client.post("/memory/embed", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["status"] == "busy"


def test_memory_distill_runs_job(client, auth_headers):
    payload = {
        "status": "success",
        "detail": "Distilled 2 facts from 1 staging rows.",
        "facts_written": 2,
        "rows_scanned": 1,
        "duration_seconds": 0.05,
        "limit": 50,
    }
    with patch("src.api.routes.memory.run_distill_job", return_value=payload) as mocked:
        response = client.post(
            "/memory/distill",
            headers=auth_headers,
            json={"sources": ["agent_memories"], "limit": 10},
        )
    assert response.status_code == 200
    assert response.json()["facts_written"] == 2
    mocked.assert_called_once_with(["agent_memories"], 10)


def test_memory_distill_missing_openai_key(client, auth_headers):
    from src.ai.memory.errors import LlmNotConfiguredError

    with patch(
        "src.api.routes.memory.run_distill_job",
        side_effect=LlmNotConfiguredError("OPENAI_API_KEY is not configured"),
    ):
        response = client.post("/memory/distill", headers=auth_headers)
    assert response.status_code == 503
    assert "OPENAI_API_KEY" in response.json()["detail"]


def test_memory_episodic_runs_job(client, auth_headers):
    payload = {
        "status": "success",
        "detail": "Extracted 1 events from 1 staging rows.",
        "events_written": 1,
        "rows_scanned": 1,
        "duration_seconds": 0.05,
        "limit": 50,
    }
    with patch("src.api.routes.memory.run_episodic_job", return_value=payload):
        response = client.post("/memory/episodic", headers=auth_headers, json={})
    assert response.status_code == 200
    assert response.json()["events_written"] == 1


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
    ):
        response = client.post(
            "/memory/search",
            headers=auth_headers,
            json={"query": "pricing", "limit": 3, "sources": ["agent_memories"]},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["results"][0]["id"] == "abc"
    assert body["results"][0]["score"] == 0.91


def test_memory_search_validation(client, auth_headers):
    response = client.post(
        "/memory/search",
        headers=auth_headers,
        json={"query": ""},
    )
    assert response.status_code == 422

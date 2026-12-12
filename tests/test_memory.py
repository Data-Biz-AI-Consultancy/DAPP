"""Memory / AI routes."""

from unittest.mock import patch


def test_memory_stubs_require_auth(client, api_key):
    for path in (
        "/memory/embed",
        "/memory/distill",
        "/memory/episodic",
        "/memory/search",
    ):
        kwargs = {}
        if path.endswith("/search"):
            kwargs["json"] = {"query": "hello"}
        response = client.post(path, **kwargs)
        assert response.status_code == 401, path


def test_memory_stub_happy_paths(client, auth_headers):
    cases = [
        ("/memory/distill", {}),
        ("/memory/episodic", {}),
    ]
    for path, kwargs in cases:
        response = client.post(path, headers=auth_headers, **kwargs)
        assert response.status_code == 200, path
        body = response.json()
        assert body["status"] == "not_implemented"
        assert "detail" in body


def test_memory_embed_runs_job(client, auth_headers):
    payload = {
        "status": "success",
        "detail": "Embedded 2 rows.",
        "embedded": {"notion_pages": 2, "substack_posts": 0, "linkedin_posts": 0},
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
        "embedded": {"notion_pages": 0, "substack_posts": 0, "linkedin_posts": 0},
        "skipped_empty": 0,
        "duration_seconds": 0.0,
        "limit": 200,
    }
    with patch("src.api.routes.memory.run_embed_job", return_value=payload):
        response = client.post("/memory/embed", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["status"] == "busy"


def test_memory_search_returns_hits(client, auth_headers):
    hits = [
        {
            "id": "abc",
            "source": "notion_pages",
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
            json={"query": "pricing", "limit": 3, "sources": ["notion_pages"]},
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

"""Memory stub routes."""


def test_memory_stubs_require_auth(client, api_key):
    for path in (
        "/memory/embed",
        "/memory/distill",
        "/memory/episodic",
        "/memory/ingest/notion",
        "/memory/search",
    ):
        method = client.post
        kwargs = {}
        if path.endswith("/search"):
            kwargs["json"] = {"query": "hello"}
        response = method(path, **kwargs)
        assert response.status_code == 401, path


def test_memory_stub_happy_paths(client, auth_headers):
    cases = [
        ("/memory/embed", {}),
        ("/memory/distill", {}),
        ("/memory/episodic", {}),
        ("/memory/ingest/notion_pages", {}),
        ("/memory/search", {"json": {"query": "pricing", "limit": 3}}),
    ]
    for path, kwargs in cases:
        response = client.post(path, headers=auth_headers, **kwargs)
        assert response.status_code == 200, path
        body = response.json()
        assert body["status"] == "not_implemented"
        assert "detail" in body


def test_memory_search_validation(client, auth_headers):
    response = client.post(
        "/memory/search",
        headers=auth_headers,
        json={"query": ""},
    )
    assert response.status_code == 422

"""Unit tests for Buffer GraphQL → MotherDuck ingest (no network)."""

from datetime import datetime, timezone

import httpx

from src.olap.data_ingestion import ingest_buffer as buffer


def test_parse_post_node_metrics():
    node = {
        "id": "post-1",
        "text": "Hello Buffer",
        "dueAt": "2026-01-15T10:00:00Z",
        "status": "sent",
        "metrics": [
            {"type": "comments", "value": 3},
            {"type": "engagementRate", "value": 0.125},
        ],
    }
    row = buffer.parse_post_node(node, channel_id="ch-99")
    assert row["id"] == "post-1"
    assert row["channel_id"] == "ch-99"
    assert row["comments"] == 3
    assert row["engagement_rate"] == 0.125
    assert row["processed"] == 0
    assert row["due_at"] == datetime(2026, 1, 15, 10, 0, tzinfo=timezone.utc)


def test_parse_posts_page_and_pagination_fields():
    data = {
        "posts": {
            "edges": [
                {
                    "node": {
                        "id": "p1",
                        "text": "A",
                        "dueAt": None,
                        "status": "draft",
                        "metrics": [],
                    }
                }
            ],
            "pageInfo": {"endCursor": "cursor-abc", "hasNextPage": True},
        }
    }
    rows, page_info = buffer.parse_posts_page(data, channel_id="c1")
    assert len(rows) == 1
    assert rows[0]["id"] == "p1"
    assert page_info["endCursor"] == "cursor-abc"
    assert page_info["hasNextPage"] is True


def test_parse_channels():
    data = {"channels": [{"id": "c1", "name": "LinkedIn", "service": "linkedin"}]}
    rows = buffer.parse_channels(data, organization_id="org-1")
    assert rows == [
        {
            "id": "c1",
            "name": "LinkedIn",
            "service": "linkedin",
            "organization_id": "org-1",
            "active": True,
        }
    ]


def test_graphql_request_raises_on_errors():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"errors": [{"message": "bad query", "extensions": {"code": "BAD"}}]})

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        try:
            buffer.graphql_request(client, "query { x }")
            assert False, "expected RuntimeError"
        except RuntimeError as exc:
            assert "BAD" in str(exc)


def test_collect_buffer_rows_mocked():
    call = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        body = request.read().decode()
        call["n"] += 1
        if "GetOrganizations" in body:
            return httpx.Response(
                200,
                json={"data": {"account": {"organizations": [{"id": "org1", "name": "Acme"}]}}},
            )
        if "GetChannels" in body:
            return httpx.Response(
                200,
                json={
                    "data": {
                        "channels": [{"id": "ch1", "name": "LI", "service": "linkedin"}],
                    }
                },
            )
        if "GetPosts" in body:
            return httpx.Response(
                200,
                json={
                    "data": {
                        "posts": {
                            "edges": [
                                {
                                    "node": {
                                        "id": "post1",
                                        "text": "Hi",
                                        "dueAt": "2026-02-01T12:00:00Z",
                                        "status": "sent",
                                        "metrics": [{"type": "views", "value": 10}],
                                    }
                                }
                            ],
                            "pageInfo": {"endCursor": None, "hasNextPage": False},
                        }
                    }
                },
            )
        return httpx.Response(200, json={"data": {}})

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        channels, posts = buffer.collect_buffer_rows(client, page_size=50)

    assert call["n"] == 3
    assert len(channels) == 1
    assert channels[0]["id"] == "ch1"
    assert len(posts) == 1
    assert posts[0]["views"] == 10


def test_require_api_key_missing(monkeypatch):
    monkeypatch.delenv("BUFFER_API_KEY", raising=False)
    try:
        buffer.require_api_key()
        assert False, "expected RuntimeError"
    except RuntimeError as exc:
        assert "BUFFER_API_KEY" in str(exc)

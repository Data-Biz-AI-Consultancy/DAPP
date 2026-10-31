"""Unit tests for Zernio API → MotherDuck ingest (no network)."""

from datetime import datetime, timezone

import httpx

from src.olap.data_ingestion import ingest_zernio as zernio


def test_get_metric_value():
    assert zernio.get_metric_value(5) == 5
    assert zernio.get_metric_value({"total": 12}) == 12
    assert zernio.get_metric_value(None) == 0


def test_parse_linkedin_accounts():
    payload = {
        "data": [
            {"id": "a1", "platform": "linkedin", "username": "biz", "metadata": {"accountType": "organization"}},
            {"id": "x2", "platform": "twitter"},
        ]
    }
    rows = zernio.parse_linkedin_accounts(payload)
    assert len(rows) == 1
    assert rows[0]["account_id"] == "a1"
    assert rows[0]["account_type"] == "organization"


def test_parse_account_analytics_and_posts():
    fetched = datetime(2026, 1, 1, tzinfo=timezone.utc)
    account = {"account_id": "acc-1", "platform": "linkedin", "username": "u1"}
    analytics = zernio.parse_account_analytics(
        {"metrics": {"IMPRESSION": 100, "REACTION": 3}},
        account=account,
        fetched_at=fetched,
    )
    assert analytics["impressions"] == 100
    assert analytics["reactions"] == 3
    assert analytics["account_id"] == "acc-1"

    posts = zernio.parse_posts(
        {"posts": [{"id": "p1", "message": "Hi", "permalink": "https://li/p1", "createdAt": "2026-02-01T10:00:00Z"}]},
        account_id="acc-1",
        fetched_at=fetched,
    )
    assert len(posts) == 1
    assert posts[0]["id"] == "p1"
    assert posts[0]["content"] == "Hi"


def test_parse_post_analytics_and_timeline():
    fetched = datetime(2026, 1, 1, tzinfo=timezone.utc)
    pa = zernio.parse_post_analytics(
        {"analytics": {"impressions": 50, "likes": 2}},
        post_id="p9",
        fetched_at=fetched,
    )
    assert pa is not None
    assert pa["post_id"] == "p9"
    assert pa["impressions"] == 50

    timeline = zernio.parse_post_timeline(
        {
            "postId": "p9",
            "timeline": [{"date": "2026-02-01T00:00:00Z", "likes": 1, "views": 10}],
        },
        post_id="p9",
        fetched_at=fetched,
    )
    assert len(timeline) == 1
    assert timeline[0]["date"] == "2026-02-01"
    assert timeline[0]["views"] == 10


def test_parse_content_decay():
    fetched = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows = zernio.parse_content_decay(
        {"buckets": [{"bucketOrder": 1, "bucketLabel": "day1", "avgPctOfFinal": 0.5, "postCount": 4}]},
        fetched_at=fetched,
    )
    assert rows[0]["bucket_order"] == 1
    assert rows[0]["avg_pct_of_final"] == 0.5


def test_account_analytics_path():
    org = {"account_id": "1", "account_type": "organization"}
    personal = {"account_id": "2", "account_type": "person"}
    assert "org-aggregate-analytics" in zernio.account_analytics_path("https://zernio.com/api/v1", org)
    assert "/accounts/2/linkedin-aggregate-analytics" in zernio.account_analytics_path(
        "https://zernio.com/api/v1", personal
    )


def test_collect_zernio_rows_mocked():
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/accounts") and "follower-stats" not in path and "posts" not in path:
            return httpx.Response(
                200,
                json={"data": [{"id": "acc1", "platform": "linkedin", "username": "me"}]},
            )
        if "org-aggregate-analytics" in path or "linkedin-aggregate-analytics" in path:
            return httpx.Response(200, json={"metrics": {"IMPRESSION": 10}})
        if path.endswith("/posts"):
            return httpx.Response(
                200,
                json={"posts": [{"id": "post1", "message": "Hello", "createdAt": "2026-03-01T12:00:00Z"}]},
            )
        if "linkedin-post-analytics" in path:
            return httpx.Response(200, json={"analytics": {"impressions": 7, "likes": 1}})
        if "post-timeline" in path:
            return httpx.Response(
                200,
                json={"postId": "post1", "timeline": [{"date": "2026-03-01", "views": 3}]},
            )
        if "follower-stats" in path:
            return httpx.Response(
                200,
                json={"accounts": [{"_id": "acc1", "currentFollowers": 100, "lastUpdated": "2026-03-01T00:00:00Z"}]},
            )
        if "content-decay" in path:
            return httpx.Response(
                200,
                json={"buckets": [{"bucket_order": 0, "bucket_label": "0-1d", "avg_pct_of_final": 0.2, "post_count": 1}]},
            )
        return httpx.Response(404, json={"error": "not found"})

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport, base_url="https://zernio.com/api/v1") as client:
        posts, pa, aa, followers, timeline, decay = zernio.collect_zernio_rows(
            client, base="https://zernio.com/api/v1", request_delay=0
        )

    assert len(posts) == 1
    assert posts[0]["id"] == "post1"
    assert len(pa) == 1
    assert pa[0]["impressions"] == 7
    assert len(aa) == 1
    assert len(followers) >= 1
    assert len(timeline) == 1
    assert len(decay) == 1


def test_require_api_key_missing(monkeypatch):
    monkeypatch.delenv("ZERNIO_API_KEY", raising=False)
    try:
        zernio.require_api_key()
        assert False, "expected RuntimeError"
    except RuntimeError as exc:
        assert "ZERNIO_API_KEY" in str(exc)

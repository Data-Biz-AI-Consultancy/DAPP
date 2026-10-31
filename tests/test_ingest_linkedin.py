"""Unit tests for LinkedIn Member Data Portability → MotherDuck ingest (no network)."""

from datetime import datetime, timezone

import httpx

from src.olap.data_ingestion import linkedin_portability as li
from src.olap.data_ingestion import ingest_linkedin as ingest


def test_parse_ugc_posts_from_snapshot_extracts_urn():
    records = [
        {
            "ShareLink": "https://www.linkedin.com/feed/update/urn%3Ali%3Aactivity%3A123",
            "ShareCommentary": "Hello world",
            "Date": "2026-01-10T08:00:00Z",
        }
    ]
    rows = li.parse_ugc_posts_from_snapshot(records)
    assert len(rows) == 1
    assert rows[0]["id"] == "urn:li:activity:123"
    assert rows[0]["content"] == "Hello world"
    assert rows[0]["author"] == "me"
    assert rows[0]["processed"] == 0


def test_parse_all_comments_and_likes():
    action = {
        "Link": "https://www.linkedin.com/posts/foo?share=urn%3Ali%3Aactivity%3A999",
        "Date": "2026-02-01 12:30:00",
        "Message": "Nice post",
    }
    comments = li.parse_all_comments([action])
    likes = li.parse_all_likes([{**action, "Message": ""}])
    assert comments[0]["post_id"] == "urn:li:activity:999"
    assert comments[0]["content"] == "Nice post"
    assert likes[0]["post_id"] == "urn:li:activity:999"
    assert "like" in likes[0]["id"]


def test_parse_social_action_changelog_filters():
    elements = [
        {
            "resourceName": "socialActions/comments",
            "resourceId": "c1",
            "actor": "urn:li:person:1",
            "activity": {
                "object": "urn:li:activity:42",
                "message": {"text": "Comment text"},
                "created": {"time": 1_700_000_000_000},
            },
        },
        {
            "resourceName": "socialActions/likes",
            "id": "l1",
            "actor": "urn:li:person:2",
            "activity": {"object": "urn:li:activity:42", "created": {"time": 1_700_000_000_000}},
        },
        {"resourceName": "messages", "id": "skip"},
    ]
    comments = li.parse_social_action_comments(elements)
    likes = li.parse_social_action_likes(elements)
    assert len(comments) == 1
    assert comments[0]["post_id"] == "urn:li:activity:42"
    assert comments[0]["content"] == "Comment text"
    assert len(likes) == 1
    assert likes[0]["id"] == "l1"


def test_parse_invitations_dedupe_and_updated_at():
    records = [
        {
            "To": "Alice",
            "From": "Bob",
            "Direction": "OUTGOING",
            "inviterProfileUrl": "https://linkedin.com/in/bob",
            "inviteeProfileUrl": "https://linkedin.com/in/alice",
            "Message": "Hi",
            "Sent At": "2026-03-01T10:00:00Z",
        },
        {
            "To": "Alice",
            "From": "Bob",
            "Direction": "OUTGOING",
            "inviterProfileUrl": "https://linkedin.com/in/bob",
            "inviteeProfileUrl": "https://linkedin.com/in/alice",
            "Message": "Hi",
            "Sent At": "2026-03-01T10:00:00Z",
        },
    ]
    deduped = li.parse_invitations(records, dedupe=True)
    assert len(deduped) == 1
    with_updated = li.parse_invitations(records[:1], dedupe=False, include_updated_at=True)
    assert "updated_at" in with_updated[0]


def test_fetch_member_snapshot_pagination_mocked():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(
                200,
                json={
                    "elements": [
                        {
                            "snapshotData": [{"Search Query": "data engineer", "Search Date": "2026-01-01"}],
                        }
                    ]
                },
            )
        return httpx.Response(200, json={"elements": []})

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        rows = li.fetch_member_snapshot(
            client,
            base="https://api.linkedin.com/rest",
            headers={"Authorization": "Bearer x"},
            domain="SEARCHES",
            paginate=True,
            page_size=100,
        )
    assert calls["n"] == 2
    assert len(rows) == 1


def test_collect_linkedin_rows_mocked():
    domain_responses = {
        "MEMBER_SHARE_INFO": {"elements": [{"snapshotData": [{"ShareLink": "x", "ShareCommentary": "p", "Date": "2026-01-01"}]}]},
        "ALL_COMMENTS": {"elements": []},
        "ALL_LIKES": {"elements": []},
        "INVITATIONS": {"elements": []},
        "INBOX": {"elements": []},
        "CONNECTIONS": {"elements": []},
        "MEMBER_FOLLOWING": {"elements": []},
        "SEARCHES": {"elements": []},
        "JOB_APPLICATIONS": {"elements": []},
        "JOB_SEEKER_PREFERENCES": {"elements": []},
    }

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "memberChangeLogs" in url:
            return httpx.Response(200, json={"elements": []})
        for domain, payload in domain_responses.items():
            if f"domain={domain}" in url:
                return httpx.Response(200, json=payload)
        return httpx.Response(404, json={})

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        rows = ingest.collect_linkedin_rows(
            client,
            base="https://api.linkedin.com/rest",
            headers={"Authorization": "Bearer test"},
            page_size=100,
            request_delay=0,
        )
    ugc_posts = rows[0]
    assert len(ugc_posts) == 1
    assert ugc_posts[0]["content"] == "p"


def test_require_access_token_missing(monkeypatch):
    monkeypatch.delenv("LINKEDIN_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("LINKEDIN_MEMBER_DATA_PORTABILITY_API_TOKEN", raising=False)
    try:
        li.require_access_token()
        assert False, "expected RuntimeError"
    except RuntimeError as exc:
        assert "LINKEDIN_ACCESS_TOKEN" in str(exc)


def test_parse_iso_datetime_variants():
    assert li.parse_iso_datetime("2026-01-15T10:00:00Z") == datetime(2026, 1, 15, 10, 0, tzinfo=timezone.utc)
    assert li.parse_iso_datetime(1_700_000_000_000) is not None

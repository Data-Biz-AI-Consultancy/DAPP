"""Unit tests for Meetup.com → MotherDuck ingest (no network)."""

from datetime import datetime, timedelta, timezone

from src.olap.data_ingestion import ingest_meetup as meetup


def _fake_next_data(events: list[dict]) -> str:
    apollo = {}
    for ev in events:
        apollo[f"Event:{ev['id']}"] = ev
    payload = {
        "props": {"pageProps": {"__APOLLO_STATE__": apollo}},
    }
    import json

    return (
        '<html><script id="__NEXT_DATA__" type="application/json">'
        + json.dumps(payload)
        + "</script></html>"
    )


def test_parse_events_from_html_filters_by_date():
    now = datetime.now(timezone.utc)
    html = _fake_next_data(
        [
            {
                "id": "keep-me",
                "title": "Recent Meetup",
                "description": "<p>Hello &amp; welcome</p>",
                "eventUrl": "https://www.meetup.com/e/1",
                "dateTime": now.isoformat(),
            },
            {
                "id": "drop-me",
                "title": "Old Meetup",
                "description": "old",
                "eventUrl": "https://www.meetup.com/e/2",
                "dateTime": (now - timedelta(days=60)).isoformat(),
            },
        ]
    )
    rows = meetup.parse_events_from_html(
        html,
        search_id=1,
        search_name="Business & Career",
        start_date=now - timedelta(days=30),
    )
    assert len(rows) == 1
    assert rows[0]["id"] == "keep-me"
    assert rows[0]["description"] == "Hello & welcome"
    assert rows[0]["search_id"] == 1


def test_load_searches_default(monkeypatch):
    monkeypatch.delenv("MEETUP_SEARCHES_JSON", raising=False)
    searches = meetup.load_searches()
    assert len(searches) >= 1
    assert "search_url" in searches[0]


def test_load_searches_from_env(monkeypatch):
    monkeypatch.setenv(
        "MEETUP_SEARCHES_JSON",
        '[{"id": 9, "name": "Custom", "search_url": "https://www.meetup.com/find/?q=ai"}]',
    )
    searches = meetup.load_searches()
    assert searches[0]["id"] == 9
    assert searches[0]["name"] == "Custom"

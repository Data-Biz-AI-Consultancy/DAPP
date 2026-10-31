"""Unit tests for Reddit RSS → MotherDuck ingest (no network)."""

from datetime import datetime, timedelta, timezone

from src.olap.data_ingestion import ingest_reddit as reddit

SAMPLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>t3_abc123</id>
    <title>Hello world</title>
    <author><name>/u/tester</name></author>
    <content type="html">&lt;p&gt;Body &amp;amp; more&lt;/p&gt;</content>
    <link href="https://www.reddit.com/r/smallbusiness/comments/abc123/hello/"/>
    <updated>{updated}</updated>
  </entry>
  <entry>
    <id>t3_old999</id>
    <title>Old post</title>
    <author><name>olduser</name></author>
    <content type="html">ancient</content>
    <link href="https://www.reddit.com/r/smallbusiness/comments/old999/x/"/>
    <updated>{old}</updated>
  </entry>
</feed>
"""


def test_parse_reddit_rss_filters_window():
    now = datetime.now(timezone.utc)
    xml = SAMPLE_RSS.format(
        updated=now.isoformat().replace("+00:00", "Z"),
        old=(now - timedelta(days=10)).isoformat().replace("+00:00", "Z"),
    )
    rows = reddit.parse_reddit_rss(
        xml,
        subreddit_id=1,
        subreddit_name="smallbusiness",
        start_date=now - timedelta(days=1),
        end_date=now + timedelta(days=1),
    )
    assert len(rows) == 1
    assert rows[0]["id"] == "abc123"
    assert rows[0]["author"] == "tester"
    assert "Body" in rows[0]["content"]
    assert rows[0]["subreddit_id"] == 1


def test_load_subreddits_default(monkeypatch):
    monkeypatch.delenv("REDDIT_SUBREDDITS_JSON", raising=False)
    subs = reddit.load_subreddits()
    assert any(s["name"] == "smallbusiness" for s in subs)


def test_load_subreddits_env(monkeypatch):
    monkeypatch.setenv(
        "REDDIT_SUBREDDITS_JSON",
        '[{"id": 42, "name": "datascience"}]',
    )
    subs = reddit.load_subreddits()
    assert subs == [{"id": 42, "name": "datascience"}]

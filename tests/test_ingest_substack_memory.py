"""Unit tests for Substack RSS → m_staging (no network / no DB)."""

from datetime import datetime, timedelta, timezone

from src.ai.connectors import substack

SAMPLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <item>
      <guid>https://example.substack.com/p/hello-post</guid>
      <title>Hello Post</title>
      <author>Author Name</author>
      <description>&lt;p&gt;Body &amp;amp; text&lt;/p&gt;</description>
      <link>https://example.substack.com/p/hello-post</link>
      <pubDate>{pub}</pubDate>
    </item>
    <item>
      <guid>https://example.substack.com/p/old-post</guid>
      <title>Old</title>
      <description>old</description>
      <link>https://example.substack.com/p/old-post</link>
      <pubDate>{old}</pubDate>
    </item>
  </channel>
</rss>
"""


def test_parse_substack_rss_filters_window():
    now = datetime.now(timezone.utc)
    xml = SAMPLE_RSS.format(
        pub=now.strftime("%a, %d %b %Y %H:%M:%S +0000"),
        old=(now - timedelta(days=30)).strftime("%a, %d %b %Y %H:%M:%S +0000"),
    )
    rows = substack.parse_substack_rss(
        xml,
        feed_id=6,
        feed_name="Data Biz",
        start_date=now - timedelta(days=7),
        end_date=now + timedelta(days=1),
    )
    assert len(rows) == 1
    assert rows[0]["id"] == "hello-post"
    assert rows[0]["feed_id"] == 6
    assert "Body" in rows[0]["cleaned_content"]
    assert rows[0]["content_hash"]


def test_load_feeds_default(monkeypatch):
    monkeypatch.delenv("SUBSTACK_FEEDS_JSON", raising=False)
    feeds = substack.load_feeds()
    assert any(f["name"] == "Data Biz" for f in feeds)


def test_load_feeds_from_env_json(monkeypatch):
    monkeypatch.setenv(
        "SUBSTACK_FEEDS_JSON",
        '[{"id": 99, "name": "Custom", "feed_url": "https://x.substack.com/feed"}]',
    )
    feeds = substack.load_feeds()
    assert feeds[0]["id"] == 99


def test_strip_html_and_content_hash():
    assert substack._strip_html("<p>Hi &amp; bye</p>") == "Hi & bye"
    h1 = substack._content_hash("id1", "body", "2024-01-01")
    h2 = substack._content_hash("id1", "body", "2024-01-01")
    assert h1 == h2
    assert len(h1) == 64


def test_normalize_post_id_from_guid_url():
    entry = {"id": "https://example.substack.com/p/my-slug", "link": ""}
    assert substack._normalize_post_id(entry, feed_id=1) == "my-slug"


def test_collect_staging_rows_skips_failed_fetch(monkeypatch):
    monkeypatch.setattr(
        substack,
        "fetch_feed",
        lambda url: (_ for _ in ()).throw(RuntimeError("down")),
    )
    feeds = [{"id": 1, "name": "One", "feed_url": "https://a/feed"}]
    assert substack.collect_staging_rows(feeds, lookback_days=7) == []

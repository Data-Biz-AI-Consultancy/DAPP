"""Unit tests for Substack RSS → m_staging (no network / no DB)."""

from datetime import datetime, timedelta, timezone

from src.ai.connectors import ingest_substack as substack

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

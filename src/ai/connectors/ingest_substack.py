"""Substack RSS feeds → VectorDB `m_staging.substack_posts` (not MotherDuck)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from typing import Any, Dict, Iterable, List, Optional

import feedparser
import httpx
from sqlalchemy import text

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from utils import get_vector_db_engine, setup_logging

logger = setup_logging("memory-ingest-substack")

DEFAULT_FEEDS: List[Dict[str, Any]] = [
    {"id": 1, "name": "SeattleDataGuy", "feed_url": "https://seattledataguy.substack.com/feed"},
    {"id": 2, "name": "Decision", "feed_url": "https://decision.substack.com/feed"},
    {"id": 3, "name": "EngLeadership", "feed_url": "https://newsletter.eng-leadership.com/feed"},
    {"id": 4, "name": "ThrivingInEngineering", "feed_url": "https://thrivinginengineering.substack.com/feed"},
    {"id": 5, "name": "CodeLikeAGirl", "feed_url": "https://codelikeagirl.substack.com/feed"},
    {"id": 6, "name": "Data Biz", "feed_url": "https://jimmypang.substack.com/feed"},
    {"id": 7, "name": "Benn", "feed_url": "https://benn.substack.com/feed"},
    {"id": 8, "name": "nilukakavanagh", "feed_url": "https://nilukakavanagh.substack.com/feed"},
    {"id": 9, "name": "Datapreneur", "feed_url": "https://nickvaliotti.substack.com/feed"},
]

HEADERS = {
    "User-Agent": os.getenv(
        "SUBSTACK_USER_AGENT",
        "DAPP/1.0 (Data-Biz-AI-Consultancy; substack-memory-ingest)",
    ),
    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
}

UPSERT_STAGING = text(
    """
    INSERT INTO m_staging.substack_posts (
        id, feed_id, feed_name, author, title, content, cleaned_content,
        category, content_hash, published_at, processed
    ) VALUES (
        :id, :feed_id, :feed_name, :author, :title, :content, :cleaned_content,
        :category, :content_hash, :published_at, 0
    )
    ON CONFLICT (content_hash) DO UPDATE SET
        id = EXCLUDED.id,
        feed_id = EXCLUDED.feed_id,
        feed_name = EXCLUDED.feed_name,
        author = EXCLUDED.author,
        title = EXCLUDED.title,
        content = EXCLUDED.content,
        cleaned_content = EXCLUDED.cleaned_content,
        category = EXCLUDED.category,
        published_at = EXCLUDED.published_at,
        processed = 0
    """
)


def load_feeds() -> List[Dict[str, Any]]:
    raw = os.getenv("SUBSTACK_FEEDS_JSON", "").strip()
    if not raw:
        return list(DEFAULT_FEEDS)
    data = json.loads(raw)
    if not isinstance(data, list) or not data:
        raise ValueError("SUBSTACK_FEEDS_JSON must be a non-empty JSON array")
    return data


def _strip_html(text: str) -> str:
    text = re.sub(r"<[^>]*>", "", text or "")
    return unescape(text).strip()


def _content_hash(post_id: str, content: str, published_at: Any) -> str:
    raw = f"{post_id}|{published_at or ''}|{content or ''}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _parse_entry_time(entry: dict) -> datetime:
    for key in ("published", "updated", "published_parsed", "updated_parsed"):
        val = entry.get(key)
        if val is None:
            continue
        if isinstance(val, time.struct_time):
            return datetime(*val[:6], tzinfo=timezone.utc)
        if isinstance(val, str) and val.strip():
            try:
                return parsedate_to_datetime(val).astimezone(timezone.utc)
            except (TypeError, ValueError, IndexError):
                try:
                    return datetime.fromisoformat(val.replace("Z", "+00:00"))
                except ValueError:
                    continue
    return datetime.now(timezone.utc)


def _normalize_post_id(entry: dict, feed_id: int) -> str:
    raw = str(entry.get("id") or entry.get("link") or "").strip()
    if raw:
        # guid often looks like https://.../p/slug or a UUID
        if "/" in raw:
            raw = raw.rstrip("/").split("/")[-1]
        return raw[:255]
    link = str(entry.get("link") or "")
    return hashlib.sha256(f"{feed_id}|{link}".encode()).hexdigest()[:32]


def parse_substack_rss(
    xml: str,
    *,
    feed_id: int,
    feed_name: str,
    start_date: datetime,
    end_date: datetime,
) -> List[Dict[str, Any]]:
    feed = feedparser.parse(xml)
    rows: List[Dict[str, Any]] = []
    for entry in feed.entries:
        published = _parse_entry_time(entry)
        if published < start_date or published >= end_date:
            continue

        title = str(entry.get("title") or "").strip()
        author = str(entry.get("author") or feed_name).strip()
        content = ""
        if entry.get("content"):
            try:
                content = entry.content[0].get("value") or ""
            except (IndexError, AttributeError, TypeError):
                content = ""
        if not content:
            content = entry.get("summary") or entry.get("description") or ""
        cleaned = _strip_html(str(content)) or title
        post_id = _normalize_post_id(entry, feed_id)

        rows.append(
            {
                "id": post_id,
                "feed_id": feed_id,
                "feed_name": feed_name,
                "author": author[:255],
                "title": title[:1024],
                "content": str(content),
                "cleaned_content": cleaned,
                "category": None,
                "content_hash": _content_hash(post_id, cleaned, published.isoformat()),
                "published_at": published,
            }
        )
    logger.info("feed=%s posts_in_window=%s", feed_name, len(rows))
    return rows


def fetch_feed(url: str, *, retries: int = 2, timeout: float = 20.0) -> str:
    last_err: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            with httpx.Client(headers=HEADERS, follow_redirects=True) as client:
                resp = client.get(url, timeout=timeout)
                resp.raise_for_status()
                return resp.text
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            logger.warning("Substack feed fetch failed (%s) attempt=%s: %s", url, attempt + 1, exc)
            if attempt < retries:
                time.sleep(1.0 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def collect_staging_rows(
    feeds: Iterable[Dict[str, Any]],
    *,
    lookback_days: int,
) -> List[Dict[str, Any]]:
    now = datetime.now(timezone.utc)
    start_date = now - timedelta(days=lookback_days)
    end_date = now + timedelta(days=1)
    rows: List[Dict[str, Any]] = []

    for i, feed in enumerate(feeds):
        feed_id = int(feed["id"])
        name = str(feed["name"])
        url = str(feed["feed_url"])
        if i > 0:
            time.sleep(0.5)
        try:
            xml = fetch_feed(url)
        except Exception as exc:  # noqa: BLE001
            logger.error("Skipping feed=%s: %s", name, exc)
            continue
        rows.extend(
            parse_substack_rss(
                xml,
                feed_id=feed_id,
                feed_name=name,
                start_date=start_date,
                end_date=end_date,
            )
        )
    return rows


def upsert_staging(rows: List[Dict[str, Any]]) -> int:
    if not rows:
        return 0
    vector = get_vector_db_engine()
    with vector.begin() as conn:
        for row in rows:
            conn.execute(UPSERT_STAGING, row)
    return len(rows)


def run_ingestion(lookback_days: Optional[int] = None) -> Dict[str, int]:
    days = lookback_days if lookback_days is not None else int(
        os.getenv("SUBSTACK_LOOKBACK_DAYS", "7")
    )
    feeds = load_feeds()
    logger.info(
        "Substack RSS → VectorDB m_staging (feeds=%s lookback_days=%s)",
        len(feeds),
        days,
    )
    rows = collect_staging_rows(feeds, lookback_days=days)
    written = upsert_staging(rows)
    logger.info("Staged %s substack posts", written)
    return {"feeds": len(feeds), "staged": written}


if __name__ == "__main__":
    run_ingestion()

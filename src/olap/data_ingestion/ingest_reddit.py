"""Reddit subreddit RSS (`/r/{name}/new.rss`) → MotherDuck `s_reddit` (no Postgres)."""

from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from typing import Any, Dict, Iterable, List, Optional, Tuple

import dlt
import feedparser
import httpx

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from utils import create_motherduck_pipeline, setup_logging

logger = setup_logging("ingest-reddit")

os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"

DEFAULT_SUBREDDITS: List[Dict[str, Any]] = [
    {"id": 1, "name": "smallbusiness"},
    {"id": 4, "name": "indiebiz"},
    {"id": 5, "name": "entrepreneurship"},
    {"id": 6, "name": "advancedentrepreneur"},
    {"id": 7, "name": "entrepreneurridealong"},
    {"id": 8, "name": "growmybusiness"},
]

REDDIT_HEADERS = {
    "User-Agent": os.getenv(
        "REDDIT_USER_AGENT",
        "DAPP/1.0 (by /u/dapp_bot; Data-Biz-AI-Consultancy)",
    ),
    "Accept": "application/atom+xml, application/rss+xml, application/xml, text/xml, */*",
}


def load_subreddits() -> List[Dict[str, Any]]:
    raw = os.getenv("REDDIT_SUBREDDITS_JSON", "").strip()
    if not raw:
        return list(DEFAULT_SUBREDDITS)
    data = json.loads(raw)
    if not isinstance(data, list) or not data:
        raise ValueError("REDDIT_SUBREDDITS_JSON must be a non-empty JSON array")
    return data


def _strip_html(text: str) -> str:
    text = re.sub(r"<[^>]*>", "", text or "")
    return unescape(text).strip()


def _parse_entry_time(entry: dict) -> datetime:
    for key in ("updated", "published", "updated_parsed", "published_parsed"):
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


def _normalize_post_id(raw_id: str) -> str:
    raw_id = (raw_id or "").strip()
    if "/" in raw_id:
        raw_id = raw_id.rstrip("/").split("/")[-1]
    if raw_id.startswith("t3_"):
        raw_id = raw_id[3:]
    return raw_id


def parse_reddit_rss(
    xml: str,
    *,
    subreddit_id: int,
    subreddit_name: str,
    start_date: datetime,
    end_date: datetime,
) -> List[Dict[str, Any]]:
    """Parse Reddit Atom/RSS XML into `s_reddit.posts`-shaped rows."""
    feed = feedparser.parse(xml)
    rows: List[Dict[str, Any]] = []
    for entry in feed.entries:
        raw_id = entry.get("id") or entry.get("link") or ""
        post_id = _normalize_post_id(str(raw_id))
        if not post_id:
            continue

        author = str(entry.get("author") or "unknown").strip()
        if author.startswith("/u/"):
            author = author[3:]

        title = str(entry.get("title") or "").strip()
        content = ""
        if entry.get("content"):
            try:
                content = entry.content[0].get("value") or ""
            except (IndexError, AttributeError, TypeError):
                content = ""
        if not content:
            content = entry.get("summary") or entry.get("description") or ""
        content = _strip_html(str(content)) or title

        link = entry.get("link")
        created_at = _parse_entry_time(entry)
        if created_at < start_date or created_at >= end_date:
            continue

        rows.append(
            {
                "id": post_id,
                "subreddit_id": int(subreddit_id),
                "author": author[:255],
                "title": title[:1024],
                "content": content[:5000],
                "url": (str(link) if link else None),
                "score": 0,
                "created_at": created_at,
                "processed": 0,
                "subreddit_name": subreddit_name,
            }
        )
    logger.info("r/%s posts_in_window=%s", subreddit_name, len(rows))
    return rows


def fetch_subreddit_rss(name: str, *, retries: int = 2, timeout: float = 15.0) -> str:
    url = f"https://www.reddit.com/r/{name}/new.rss"
    last_err: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            with httpx.Client(headers=REDDIT_HEADERS, follow_redirects=True) as client:
                resp = client.get(url, timeout=timeout)
                resp.raise_for_status()
                return resp.text
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            logger.warning("Reddit RSS fetch failed r/%s attempt=%s: %s", name, attempt + 1, exc)
            if attempt < retries:
                time.sleep(1.0 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def collect_reddit_rows(
    subreddits: Iterable[Dict[str, Any]],
    *,
    lookback_days: int,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    now = datetime.now(timezone.utc)
    start_date = now - timedelta(days=lookback_days)
    end_date = now + timedelta(days=1)

    monitored: List[Dict[str, Any]] = []
    posts: List[Dict[str, Any]] = []

    for i, sub in enumerate(subreddits):
        sub_id = int(sub["id"])
        name = str(sub["name"]).lstrip("r/")
        monitored.append({"id": sub_id, "name": name, "active": True})
        if i > 0:
            time.sleep(1.0)
        try:
            xml = fetch_subreddit_rss(name)
        except Exception as exc:  # noqa: BLE001
            logger.error("Skipping r/%s: %s", name, exc)
            continue
        posts.extend(
            parse_reddit_rss(
                xml,
                subreddit_id=sub_id,
                subreddit_name=name,
                start_date=start_date,
                end_date=end_date,
            )
        )

    return monitored, posts


def run_ingestion():
    os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"
    lookback_days = int(os.getenv("REDDIT_LOOKBACK_DAYS", "1"))
    subreddits = load_subreddits()
    logger.info(
        "Reddit RSS → MotherDuck (subreddits=%s lookback_days=%s)",
        len(subreddits),
        lookback_days,
    )

    monitored, posts = collect_reddit_rows(subreddits, lookback_days=lookback_days)

    @dlt.resource(name="subreddits_monitored", write_disposition="merge", primary_key="id")
    def subreddits_monitored():
        yield from monitored

    @dlt.resource(name="posts", write_disposition="merge", primary_key="id")
    def posts_resource():
        for row in posts:
            # MotherDuck table mirrors ops schema; drop helper field
            yield {k: v for k, v in row.items() if k != "subreddit_name"}

    pipeline = create_motherduck_pipeline(
        pipeline_name="reddit_ingestion",
        dataset_name="s_reddit",
    )
    load_info = pipeline.run([subreddits_monitored, posts_resource])
    logger.info("Reddit ingestion completed:\n%s", load_info)


if __name__ == "__main__":
    run_ingestion()

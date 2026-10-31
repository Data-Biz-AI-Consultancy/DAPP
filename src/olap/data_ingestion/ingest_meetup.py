"""Meetup.com find pages → MotherDuck `s_meetup` (no Postgres staging)."""

from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from html import unescape
from typing import Any, Dict, Iterable, List, Optional

import dlt
import httpx

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from utils import create_motherduck_pipeline, setup_logging

logger = setup_logging("ingest-meetup")

os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"

_NEXT_DATA_RE = re.compile(
    r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
    re.DOTALL,
)

DEFAULT_SEARCHES: List[Dict[str, Any]] = [
    {
        "id": 1,
        "name": "Business & Career",
        "search_url": "https://www.meetup.com/find/?categoryId=405&source=EVENTS",
    },
    {
        "id": 2,
        "name": "Social Activities",
        "search_url": "https://www.meetup.com/find/?categoryId=652&source=EVENTS",
    },
]

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml",
}


def load_searches() -> List[Dict[str, Any]]:
    raw = os.getenv("MEETUP_SEARCHES_JSON", "").strip()
    if not raw:
        return list(DEFAULT_SEARCHES)
    data = json.loads(raw)
    if not isinstance(data, list) or not data:
        raise ValueError("MEETUP_SEARCHES_JSON must be a non-empty JSON array")
    return data


def fetch_html(url: str, *, retries: int = 2, timeout: float = 20.0) -> str:
    last_err: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            with httpx.Client(headers=BROWSER_HEADERS, follow_redirects=True) as client:
                resp = client.get(url, timeout=timeout)
                resp.raise_for_status()
                return resp.text
        except Exception as exc:  # noqa: BLE001 — retry network/HTML failures
            last_err = exc
            logger.warning("Meetup fetch failed (%s) attempt=%s: %s", url, attempt + 1, exc)
            if attempt < retries:
                time.sleep(1.0 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def _strip_html(text: str) -> str:
    text = re.sub(r"<[^>]*>", "", text or "")
    return unescape(text).strip()


def parse_events_from_html(
    html: str,
    *,
    search_id: int,
    search_name: str,
    start_date: datetime,
) -> List[Dict[str, Any]]:
    """Extract Event:* nodes from Meetup Next.js `__NEXT_DATA__` / Apollo state."""
    match = _NEXT_DATA_RE.search(html)
    if not match:
        logger.warning("No __NEXT_DATA__ for search=%s", search_name)
        return []

    try:
        data = json.loads(match.group(1))
    except json.JSONDecodeError as exc:
        logger.warning("Invalid __NEXT_DATA__ JSON for search=%s: %s", search_name, exc)
        return []

    apollo = (
        data.get("props", {})
        .get("pageProps", {})
        .get("__APOLLO_STATE__")
    )
    if not isinstance(apollo, dict):
        logger.warning("No __APOLLO_STATE__ for search=%s", search_name)
        return []

    rows: List[Dict[str, Any]] = []
    for key, event in apollo.items():
        if not str(key).startswith("Event:"):
            continue
        if not isinstance(event, dict) or not event.get("id") or not event.get("title"):
            continue

        title = str(event["title"])
        description = _strip_html(str(event.get("description") or "")) or title
        url = str(event.get("eventUrl") or "")
        event_time_raw = event.get("dateTime") or datetime.now(timezone.utc).isoformat()
        try:
            event_time = datetime.fromisoformat(str(event_time_raw).replace("Z", "+00:00"))
        except ValueError:
            continue
        if event_time.tzinfo is None:
            event_time = event_time.replace(tzinfo=timezone.utc)

        if event_time < start_date:
            continue

        rows.append(
            {
                "id": str(event["id"]),
                "search_id": int(search_id),
                "search_name": search_name,
                "title": title[:1024],
                "description": description[:5000],
                "url": url[:2048],
                "published_at": event_time,
                "processed": 0,
            }
        )
    logger.info("Search=%s events=%s", search_name, len(rows))
    return rows


def collect_meetup_rows(
    searches: Iterable[Dict[str, Any]],
    *,
    lookback_days: int,
) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    start_date = datetime.now(timezone.utc) - timedelta(days=lookback_days)
    monitored: List[Dict[str, Any]] = []
    results: List[Dict[str, Any]] = []

    for i, search in enumerate(searches):
        search_id = int(search["id"])
        name = str(search["name"])
        search_url = str(search["search_url"])
        monitored.append(
            {
                "id": search_id,
                "name": name,
                "search_url": search_url,
                "active": True,
            }
        )
        if i > 0:
            time.sleep(1.0)
        try:
            html = fetch_html(search_url)
        except Exception as exc:  # noqa: BLE001
            logger.error("Skipping search=%s: %s", name, exc)
            continue
        results.extend(
            parse_events_from_html(
                html,
                search_id=search_id,
                search_name=name,
                start_date=start_date,
            )
        )

    return monitored, results


def run_ingestion():
    os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"
    lookback_days = int(os.getenv("MEETUP_LOOKBACK_DAYS", "30"))
    searches = load_searches()
    logger.info(
        "Meetup.com → MotherDuck (searches=%s lookback_days=%s)",
        len(searches),
        lookback_days,
    )

    monitored, results = collect_meetup_rows(searches, lookback_days=lookback_days)

    @dlt.resource(name="searches_monitored", write_disposition="merge", primary_key="id")
    def searches_monitored():
        yield from monitored

    @dlt.resource(name="search_results", write_disposition="merge", primary_key="id")
    def search_results():
        yield from results

    pipeline = create_motherduck_pipeline(
        pipeline_name="meetup_ingestion",
        dataset_name="s_meetup",
    )
    load_info = pipeline.run([searches_monitored, search_results])
    logger.info("Meetup ingestion completed:\n%s", load_info)


if __name__ == "__main__":
    run_ingestion()

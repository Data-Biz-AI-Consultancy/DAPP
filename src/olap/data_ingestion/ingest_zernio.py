"""Zernio REST API → MotherDuck `s_zernio` (no Postgres staging)."""

from __future__ import annotations

import os
import sys
import time
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional, Tuple

import dlt
import httpx

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from utils import create_motherduck_pipeline, setup_logging

logger = setup_logging("ingest-zernio")

os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"

DEFAULT_API_BASE = "https://zernio.com/api/v1"


def require_api_key() -> str:
    key = os.getenv("ZERNIO_API_KEY", "").strip()
    if not key:
        raise RuntimeError("ZERNIO_API_KEY is required for Zernio ingestion")
    return key


def zernio_headers(api_key: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {api_key}"}


def api_base() -> str:
    return os.getenv("ZERNIO_API_BASE_URL", DEFAULT_API_BASE).rstrip("/")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def get_metric_value(metric: Any) -> int:
    if metric is None:
        return 0
    if isinstance(metric, (int, float)):
        return int(metric)
    if isinstance(metric, dict):
        for key in ("total", "value"):
            val = metric.get(key)
            if isinstance(val, (int, float)):
                return int(val)
    try:
        parsed = int(float(metric))
        return parsed
    except (TypeError, ValueError):
        return 0


def extract_list(data: Any, *keys: str) -> List[Any]:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        if data.get("platform"):
            return [data]
        for key in keys:
            val = data.get(key)
            if isinstance(val, list):
                return val
        for val in data.values():
            if isinstance(val, list):
                return val
    return []


def parse_linkedin_accounts(payload: Any) -> List[Dict[str, Any]]:
    accounts: List[Dict[str, Any]] = []
    for acc in extract_list(payload, "data", "accounts", "results", "items"):
        if not isinstance(acc, dict):
            continue
        platform = acc.get("platform")
        if not platform or str(platform).lower() != "linkedin":
            continue
        account_id = acc.get("accountId") or acc.get("id") or acc.get("_id")
        if not account_id:
            continue
        metadata = acc.get("metadata") or {}
        accounts.append(
            {
                "account_id": str(account_id),
                "platform": str(platform).lower(),
                "username": str(acc.get("username") or ""),
                "account_type": metadata.get("accountType") if isinstance(metadata, dict) else None,
            }
        )
    return accounts


def account_analytics_path(base: str, account: Dict[str, Any]) -> str:
    account_id = account["account_id"]
    if account.get("account_type") == "organization":
        return f"{base}/analytics/linkedin/org-aggregate-analytics?accountId={account_id}"
    return f"{base}/accounts/{account_id}/linkedin-aggregate-analytics?aggregation=TOTAL"


def parse_account_analytics(payload: Any, *, account: Dict[str, Any], fetched_at: datetime) -> Dict[str, Any]:
    data = payload
    metrics: Dict[str, Any] = {}
    if isinstance(data, dict):
        metrics = data.get("metrics") or {}
    if isinstance(data, list) and data:
        first = data[0] if isinstance(data[0], dict) else {}
        metrics = first.get("metrics") or {}

    return {
        "account_id": account["account_id"],
        "platform": account.get("platform") or "linkedin",
        "username": account.get("username") or "",
        "impressions": get_metric_value(
            metrics.get("IMPRESSION") or metrics.get("impressions") or metrics.get("uniqueImpressions")
        ),
        "members_reached": get_metric_value(
            metrics.get("MEMBERS_REACHED")
            or metrics.get("members_reached")
            or metrics.get("uniqueImpressionsCount")
        ),
        "reactions": get_metric_value(
            metrics.get("REACTION") or metrics.get("reactions") or metrics.get("likeCount") or metrics.get("likes")
        ),
        "comments": get_metric_value(
            metrics.get("COMMENT") or metrics.get("comments") or metrics.get("commentCount")
        ),
        "reshares": get_metric_value(
            metrics.get("RESHARE") or metrics.get("reshares") or metrics.get("shareCount") or metrics.get("shares")
        ),
        "post_saves": get_metric_value(metrics.get("POST_SAVE") or metrics.get("post_saves") or metrics.get("saves")),
        "post_sends": get_metric_value(metrics.get("POST_SEND") or metrics.get("post_sends") or metrics.get("sends")),
        "fetched_at": fetched_at,
    }


def parse_posts(payload: Any, *, account_id: str, fetched_at: datetime) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for post in extract_list(payload, "accounts", "posts", "data", "results"):
        if not isinstance(post, dict) or not post.get("id"):
            continue
        published_raw = post.get("createdTime") or post.get("createdAt") or post.get("publishedAt")
        published_at: Optional[datetime] = None
        if published_raw:
            try:
                published_at = datetime.fromisoformat(str(published_raw).replace("Z", "+00:00"))
            except ValueError:
                published_at = None
        rows.append(
            {
                "id": str(post["id"]),
                "content": str(post.get("message") or post.get("content") or ""),
                "url": str(post.get("permalink") or post.get("url") or ""),
                "published_at": published_at,
                "fetched_at": fetched_at,
                "_account_id": account_id,
            }
        )
    return rows


def parse_post_analytics(payload: Any, *, post_id: str, fetched_at: datetime) -> Optional[Dict[str, Any]]:
    data = payload if isinstance(payload, dict) else {}
    resolved_id = data.get("postUrn") or data.get("postId") or post_id
    metrics = data.get("analytics") or data.get("metrics") or {}
    if isinstance(metrics, list):
        metrics = metrics[0] if metrics and isinstance(metrics[0], dict) else {}
    if not resolved_id:
        return None
    return {
        "post_id": str(resolved_id),
        "impressions": get_metric_value(
            metrics.get("impressions") or metrics.get("IMPRESSION") or metrics.get("uniqueImpressions")
        ),
        "likes": get_metric_value(metrics.get("likes") or metrics.get("REACTION") or metrics.get("likeCount")),
        "comments": get_metric_value(metrics.get("comments") or metrics.get("COMMENT") or metrics.get("commentCount")),
        "shares": get_metric_value(metrics.get("shares") or metrics.get("RESHARE") or metrics.get("shareCount")),
        "clicks": get_metric_value(metrics.get("clicks") or metrics.get("CLICK") or metrics.get("clickCount")),
        "saves": get_metric_value(metrics.get("saves") or metrics.get("POST_SAVE")),
        "sends": get_metric_value(metrics.get("sends") or metrics.get("POST_SEND")),
        "fetched_at": fetched_at,
    }


def _normalize_date(raw: Any) -> Optional[str]:
    if raw is None:
        return None
    text = str(raw)
    if "T" in text:
        text = text.split("T", 1)[0]
    return text[:10] if len(text) >= 10 else text


def parse_post_timeline(payload: Any, *, post_id: str, fetched_at: datetime) -> List[Dict[str, Any]]:
    data = payload if isinstance(payload, dict) else {}
    timeline = data.get("timeline") or []
    rows: List[Dict[str, Any]] = []
    for point in timeline:
        if not isinstance(point, dict):
            continue
        date_val = _normalize_date(point.get("date"))
        if not date_val:
            continue
        rows.append(
            {
                "post_id": str(data.get("postId") or post_id),
                "date": date_val,
                "impressions": get_metric_value(point.get("impressions")),
                "reach": get_metric_value(point.get("reach")),
                "likes": get_metric_value(point.get("likes")),
                "comments": get_metric_value(point.get("comments")),
                "shares": get_metric_value(point.get("shares")),
                "saves": get_metric_value(point.get("saves")),
                "clicks": get_metric_value(point.get("clicks")),
                "views": get_metric_value(point.get("views")),
                "fetched_at": fetched_at,
            }
        )
    return rows


def parse_follower_stats(payload: Any, *, fetched_at: datetime) -> List[Dict[str, Any]]:
    data = payload if isinstance(payload, dict) else {}
    accounts_list = data.get("accounts") or []
    stats_map = data.get("stats") or {}
    rows: List[Dict[str, Any]] = []

    for acc in accounts_list:
        if not isinstance(acc, dict):
            continue
        account_id = acc.get("_id") or acc.get("accountId")
        if not account_id:
            continue
        account_id = str(account_id)
        last_updated = acc.get("lastUpdated")
        last_date = _normalize_date(last_updated) or utc_now().date().isoformat()
        rows.append(
            {
                "account_id": account_id,
                "date": last_date,
                "followers_count": get_metric_value(acc.get("currentFollowers")),
                "growth": get_metric_value(acc.get("growth")),
                "growth_percentage": float(acc.get("growthPercentage") or 0),
                "fetched_at": fetched_at,
            }
        )
        timeline = stats_map.get(account_id) if isinstance(stats_map, dict) else []
        if not isinstance(timeline, list):
            timeline = []
        for point in timeline:
            if not isinstance(point, dict):
                continue
            point_date = _normalize_date(point.get("date"))
            if not point_date or point_date == last_date:
                continue
            rows.append(
                {
                    "account_id": account_id,
                    "date": point_date,
                    "followers_count": get_metric_value(point.get("followersCount") or point.get("followers")),
                    "growth": get_metric_value(point.get("growth")),
                    "growth_percentage": float(point.get("growthPercentage") or 0),
                    "fetched_at": fetched_at,
                }
            )
    return rows


def parse_content_decay(payload: Any, *, fetched_at: datetime) -> List[Dict[str, Any]]:
    data = payload if isinstance(payload, dict) else {}
    buckets = data.get("buckets") or []
    rows: List[Dict[str, Any]] = []
    for bucket in buckets:
        if not isinstance(bucket, dict):
            continue
        rows.append(
            {
                "platform": "linkedin",
                "bucket_order": int(bucket.get("bucket_order") or bucket.get("bucketOrder") or 0),
                "bucket_label": str(bucket.get("bucket_label") or bucket.get("bucketLabel") or ""),
                "avg_pct_of_final": float(bucket.get("avg_pct_of_final") or bucket.get("avgPctOfFinal") or 0),
                "post_count": get_metric_value(bucket.get("post_count") or bucket.get("postCount")),
                "fetched_at": fetched_at,
            }
        )
    return rows


def get_json(client: httpx.Client, url: str) -> Any:
    resp = client.get(url)
    resp.raise_for_status()
    return resp.json()


def collect_zernio_rows(
    client: httpx.Client,
    *,
    base: str,
    request_delay: float,
) -> Tuple[
    List[Dict[str, Any]],
    List[Dict[str, Any]],
    List[Dict[str, Any]],
    List[Dict[str, Any]],
    List[Dict[str, Any]],
    List[Dict[str, Any]],
]:
    fetched_at = utc_now()
    accounts_payload = get_json(client, f"{base}/accounts")
    linkedin_accounts = parse_linkedin_accounts(accounts_payload)
    if not linkedin_accounts:
        logger.warning("No LinkedIn accounts returned from Zernio")
        return [], [], [], [], [], []

    posts: List[Dict[str, Any]] = []
    post_analytics: List[Dict[str, Any]] = []
    post_timeline: List[Dict[str, Any]] = []
    account_analytics: List[Dict[str, Any]] = []
    follower_timeline: List[Dict[str, Any]] = []
    content_decay: List[Dict[str, Any]] = []

    try:
        decay_payload = get_json(client, f"{base}/analytics/content-decay?platform=linkedin")
        content_decay = parse_content_decay(decay_payload, fetched_at=fetched_at)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Content decay fetch skipped: %s", exc)

    for i, account in enumerate(linkedin_accounts):
        if i > 0 and request_delay > 0:
            time.sleep(request_delay)
        account_id = account["account_id"]

        try:
            analytics_url = account_analytics_path(base, account)
            account_analytics.append(
                parse_account_analytics(get_json(client, analytics_url), account=account, fetched_at=fetched_at)
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("Account analytics skipped account=%s: %s", account_id, exc)

        if request_delay > 0:
            time.sleep(request_delay)
        try:
            follower_payload = get_json(client, f"{base}/accounts/follower-stats?accountIds={account_id}")
            follower_timeline.extend(parse_follower_stats(follower_payload, fetched_at=fetched_at))
        except Exception as exc:  # noqa: BLE001
            logger.warning("Follower stats skipped account=%s: %s", account_id, exc)

        if request_delay > 0:
            time.sleep(request_delay)
        try:
            raw_posts = parse_posts(
                get_json(client, f"{base}/accounts/{account_id}/posts"),
                account_id=account_id,
                fetched_at=fetched_at,
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("Posts fetch skipped account=%s: %s", account_id, exc)
            raw_posts = []

        for j, post in enumerate(raw_posts):
            posts.append({k: v for k, v in post.items() if k != "_account_id"})
            post_id = post["id"]
            if j > 0 and request_delay > 0:
                time.sleep(request_delay)
            try:
                pa_url = f"{base}/accounts/{account_id}/linkedin-post-analytics?urn={post_id}"
                row = parse_post_analytics(get_json(client, pa_url), post_id=post_id, fetched_at=fetched_at)
                if row:
                    post_analytics.append(row)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Post analytics skipped post=%s: %s", post_id, exc)

            if request_delay > 0:
                time.sleep(request_delay)
            try:
                tl_url = f"{base}/analytics/post-timeline?postId={post_id}"
                post_timeline.extend(parse_post_timeline(get_json(client, tl_url), post_id=post_id, fetched_at=fetched_at))
            except Exception as exc:  # noqa: BLE001
                logger.warning("Post timeline skipped post=%s: %s", post_id, exc)

        logger.info("account=%s posts=%s", account_id, len(raw_posts))

    return posts, post_analytics, account_analytics, follower_timeline, post_timeline, content_decay


def run_ingestion():
    os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"
    api_key = require_api_key()
    base = api_base()
    request_delay = float(os.getenv("ZERNIO_REQUEST_DELAY_SEC", "0.25"))
    logger.info("Zernio API → MotherDuck (base=%s delay=%s)", base, request_delay)

    with httpx.Client(headers=zernio_headers(api_key), timeout=60.0) as client:
        (
            posts,
            post_analytics,
            account_analytics,
            follower_timeline,
            post_timeline,
            content_decay,
        ) = collect_zernio_rows(client, base=base, request_delay=request_delay)

    @dlt.resource(name="linkedin_posts", write_disposition="merge", primary_key="id")
    def linkedin_posts():
        yield from posts

    @dlt.resource(name="linkedin_post_analytics", write_disposition="merge", primary_key="post_id")
    def linkedin_post_analytics():
        yield from post_analytics

    @dlt.resource(name="linkedin_account_analytics", write_disposition="merge", primary_key="account_id")
    def linkedin_account_analytics():
        yield from account_analytics

    @dlt.resource(
        name="linkedin_follower_stats_timeline",
        write_disposition="merge",
        primary_key=("account_id", "date"),
    )
    def linkedin_follower_stats_timeline():
        yield from follower_timeline

    @dlt.resource(
        name="linkedin_post_timeline",
        write_disposition="merge",
        primary_key=("post_id", "date"),
    )
    def linkedin_post_timeline():
        yield from post_timeline

    @dlt.resource(
        name="linkedin_content_decay",
        write_disposition="merge",
        primary_key=("platform", "bucket_order"),
    )
    def linkedin_content_decay():
        yield from content_decay

    pipeline = create_motherduck_pipeline(
        pipeline_name="zernio_ingestion",
        dataset_name="s_zernio",
    )
    load_info = pipeline.run(
        [
            linkedin_posts,
            linkedin_post_analytics,
            linkedin_account_analytics,
            linkedin_follower_stats_timeline,
            linkedin_post_timeline,
            linkedin_content_decay,
        ]
    )
    logger.info("Zernio ingestion completed:\n%s", load_info)


if __name__ == "__main__":
    run_ingestion()

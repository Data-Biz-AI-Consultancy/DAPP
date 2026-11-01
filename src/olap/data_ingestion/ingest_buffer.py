"""Buffer GraphQL API → MotherDuck `s_buffer` (no Postgres staging)."""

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

logger = setup_logging("ingest-buffer")

os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"

BUFFER_GRAPHQL_URL = "https://api.buffer.com"

QUERY_ORGANIZATIONS = """
query GetOrganizations {
  account {
    organizations {
      id
      name
    }
  }
}
"""

QUERY_CHANNELS = """
query GetChannels($organizationId: OrganizationId!) {
  channels(input: { organizationId: $organizationId }) {
    id
    name
    service
  }
}
"""

QUERY_POSTS = """
query GetPosts($first: Int, $after: String, $input: PostsInput!) {
  posts(first: $first, after: $after, input: $input) {
    edges {
      node {
        id
        text
        dueAt
        status
        metrics {
          type
          value
        }
      }
    }
    pageInfo {
      endCursor
      hasNextPage
    }
  }
}
"""


def require_api_key() -> str:
    key = os.getenv("BUFFER_API_KEY", "").strip()
    if not key:
        raise RuntimeError("BUFFER_API_KEY is required for Buffer ingestion")
    return key


def buffer_headers(api_key: str) -> Dict[str, str]:
    return {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }


def graphql_request(
    client: httpx.Client,
    query: str,
    *,
    variables: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    payload: Dict[str, Any] = {"query": query}
    if variables is not None:
        payload["variables"] = variables
    resp = client.post(BUFFER_GRAPHQL_URL, json=payload)
    resp.raise_for_status()
    body = resp.json()
    errors = body.get("errors")
    if errors:
        first = errors[0] if isinstance(errors, list) and errors else {}
        code = (first.get("extensions") or {}).get("code", "UNKNOWN")
        message = first.get("message", str(errors))
        raise RuntimeError(f"Buffer GraphQL error ({code}): {message}")
    return body.get("data") or {}


def parse_organizations(data: Dict[str, Any]) -> List[Dict[str, str]]:
    orgs = (data.get("account") or {}).get("organizations") or []
    return [{"id": str(o["id"]), "name": str(o.get("name") or "")} for o in orgs if o.get("id")]


def parse_channels(data: Dict[str, Any], *, organization_id: str) -> List[Dict[str, Any]]:
    channels = data.get("channels") or []
    rows: List[Dict[str, Any]] = []
    for ch in channels:
        if not ch.get("id"):
            continue
        rows.append(
            {
                "id": str(ch["id"]),
                "name": str(ch.get("name") or ""),
                "service": str(ch.get("service") or ""),
                "organization_id": organization_id,
                "active": True,
            }
        )
    return rows


def metrics_to_map(metrics: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for m in metrics:
        mtype = m.get("type")
        if mtype is not None:
            out[str(mtype)] = m.get("value")
    return out


def _metric_int(metrics_map: Dict[str, Any], key: str) -> int:
    val = metrics_map.get(key)
    if val is None:
        return 0
    try:
        return int(val)
    except (TypeError, ValueError):
        return 0


def _metric_float(metrics_map: Dict[str, Any], key: str) -> float:
    val = metrics_map.get(key)
    if val is None:
        return 0.0
    try:
        return float(val)
    except (TypeError, ValueError):
        return 0.0


def parse_due_at(raw: Optional[str]) -> Optional[datetime]:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except ValueError:
        return None


def parse_post_node(node: Dict[str, Any], *, channel_id: str) -> Dict[str, Any]:
    metrics_list = node.get("metrics") or []
    metrics_map = metrics_to_map(metrics_list)
    return {
        "id": str(node["id"]),
        "text": str(node.get("text") or ""),
        "channel_id": channel_id,
        "due_at": parse_due_at(node.get("dueAt")),
        "status": str(node.get("status") or "unknown"),
        "assets": [],
        "metrics": list(metrics_list),
        "reactions": _metric_int(metrics_map, "reactions"),
        "comments": _metric_int(metrics_map, "comments"),
        "shares": _metric_int(metrics_map, "shares"),
        "reposts": _metric_int(metrics_map, "reposts"),
        "clicks": _metric_int(metrics_map, "clicks"),
        "reach": _metric_int(metrics_map, "reach"),
        "impressions": _metric_int(metrics_map, "impressions"),
        "views": _metric_int(metrics_map, "views"),
        "engagement_rate": _metric_float(metrics_map, "engagementRate"),
        "processed": 0,
    }


def parse_posts_page(
    data: Dict[str, Any],
    *,
    channel_id: str,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    posts_block = data.get("posts") or {}
    edges = posts_block.get("edges") or []
    page_info = posts_block.get("pageInfo") or {}
    rows: List[Dict[str, Any]] = []
    for edge in edges:
        node = (edge or {}).get("node")
        if not node or not node.get("id"):
            continue
        rows.append(parse_post_node(node, channel_id=channel_id))
    return rows, {
        "endCursor": page_info.get("endCursor"),
        "hasNextPage": bool(page_info.get("hasNextPage")),
    }


def fetch_all_posts_for_channel(
    client: httpx.Client,
    *,
    organization_id: str,
    channel_id: str,
    page_size: int,
) -> List[Dict[str, Any]]:
    all_posts: List[Dict[str, Any]] = []
    cursor: Optional[str] = None
    has_next = True
    while has_next:
        variables: Dict[str, Any] = {
            "first": page_size,
            "after": cursor,
            "input": {
                "organizationId": organization_id,
                "filter": {"channelIds": [channel_id]},
            },
        }
        data = graphql_request(client, QUERY_POSTS, variables=variables)
        page_posts, page_info = parse_posts_page(data, channel_id=channel_id)
        all_posts.extend(page_posts)
        has_next = bool(page_info.get("hasNextPage")) and len(page_posts) > 0
        cursor = page_info.get("endCursor")
        if has_next and cursor is None:
            has_next = False
    return all_posts


def collect_buffer_rows(
    client: httpx.Client,
    *,
    page_size: int = 50,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    org_data = graphql_request(client, QUERY_ORGANIZATIONS)
    organizations = parse_organizations(org_data)
    if not organizations:
        logger.warning("No Buffer organizations returned")
        return [], []

    channels: List[Dict[str, Any]] = []
    posts: List[Dict[str, Any]] = []

    for i, org in enumerate(organizations):
        org_id = org["id"]
        ch_data = graphql_request(
            client,
            QUERY_CHANNELS,
            variables={"organizationId": org_id},
        )
        org_channels = parse_channels(ch_data, organization_id=org_id)
        channels.extend(org_channels)
        for j, ch in enumerate(org_channels):
            if i > 0 or j > 0:
                time.sleep(0.25)
            try:
                ch_posts = fetch_all_posts_for_channel(
                    client,
                    organization_id=org_id,
                    channel_id=ch["id"],
                    page_size=page_size,
                )
            except Exception as exc:  # noqa: BLE001
                logger.error("Skipping posts for channel=%s: %s", ch["id"], exc)
                continue
            posts.extend(ch_posts)
            logger.info("channel=%s posts=%s", ch["id"], len(ch_posts))

    return channels, posts


def run_ingestion():
    os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"
    api_key = require_api_key()
    page_size = int(os.getenv("BUFFER_POSTS_PAGE_SIZE", "50"))
    logger.info("Buffer GraphQL → MotherDuck (page_size=%s)", page_size)

    with httpx.Client(headers=buffer_headers(api_key), timeout=30.0) as client:
        channels, posts = collect_buffer_rows(client, page_size=page_size)

    @dlt.resource(name="channels", write_disposition="merge", primary_key="id")
    def channels_resource():
        yield from channels

    @dlt.resource(
        name="posts",
        write_disposition="merge",
        primary_key="id",
        columns={
            "assets": {"data_type": "json"},
            "metrics": {"data_type": "json"},
        },
    )
    def posts_resource():
        yield from posts

    pipeline = create_motherduck_pipeline(
        pipeline_name="buffer_ingestion_v3",
        dataset_name="s_buffer",
    )
    load_info = pipeline.run([channels_resource, posts_resource])
    logger.info("Buffer ingestion completed:\n%s", load_info)


if __name__ == "__main__":
    run_ingestion()

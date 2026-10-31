"""LinkedIn Member Data Portability API client helpers and row parsers."""

from __future__ import annotations

import logging
import os
import re
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple
from urllib.parse import unquote

import httpx

logger = logging.getLogger("ingest-linkedin")

DEFAULT_API_BASE = "https://api.linkedin.com/rest"
URN_RE = re.compile(r"(urn:li:[a-zA-Z0-9_]+:[0-9]+)")

def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def require_access_token() -> str:
    for key in ("LINKEDIN_ACCESS_TOKEN", "LINKEDIN_MEMBER_DATA_PORTABILITY_API_TOKEN"):
        val = os.getenv(key, "").strip()
        if val:
            return val
    raise RuntimeError(
        "LINKEDIN_ACCESS_TOKEN is required for LinkedIn ingestion "
        "(Member Data Portability long-lived token; OAuth refresh is not implemented here)"
    )


def api_base() -> str:
    return os.getenv("LINKEDIN_API_BASE_URL", DEFAULT_API_BASE).rstrip("/")


def api_version() -> str:
    return os.getenv("LINKEDIN_API_VERSION") or os.getenv("LINKEDIN_VERSION", "202312")


def restli_protocol_version() -> str:
    return os.getenv("LINKEDIN_RESTLI_PROTOCOL_VERSION", "2.0.0")


def linkedin_headers(token: str) -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "X-RestLi-Protocol-Version": restli_protocol_version(),
        "LinkedIn-Version": api_version(),
        "Accept": "application/json",
    }


def parse_iso_datetime(raw: Any) -> Optional[datetime]:
    if raw is None or raw == "":
        return None
    if isinstance(raw, (int, float)):
        try:
            ts = int(raw)
            if ts > 10_000_000_000_000:
                ts //= 1_000_000
            elif ts > 10_000_000_000:
                ts //= 1000
            return datetime.fromtimestamp(ts, tz=timezone.utc)
        except (ValueError, OSError, OverflowError):
            return None
    text = str(raw).strip()
    if text.isdigit():
        return parse_iso_datetime(int(text))
    try:
        if " " in text and "T" not in text:
            text = text.replace(" ", "T") + "Z"
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


def extract_elements(data: Any) -> List[Any]:
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        elements = data.get("elements")
        if isinstance(elements, list):
            return elements
        return [data]
    return []


def extract_urn_from_link(link: str) -> Optional[str]:
    if not link:
        return None
    decoded = unquote(link)
    match = URN_RE.search(decoded)
    return match.group(1) if match else None


def slug(text: str, *, max_len: int = 80) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]", "_", text or "unknown")
    return cleaned[:max_len] if max_len else cleaned


def join_pref_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return str(value)


def flatten_snapshot_payload(data: Any) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for element in extract_elements(data):
        if not isinstance(element, dict):
            continue
        snapshot = element.get("snapshotData")
        if isinstance(snapshot, list):
            rows.extend(item for item in snapshot if isinstance(item, dict))
        elif isinstance(snapshot, dict):
            rows.append(snapshot)
    return rows


def fetch_member_snapshot(
    client: httpx.Client,
    *,
    base: str,
    headers: Dict[str, str],
    domain: str,
    paginate: bool = False,
    page_size: int = 100,
    never_error: bool = False,
) -> List[Dict[str, Any]]:
    all_rows: List[Dict[str, Any]] = []
    start = 0
    while True:
        params: Dict[str, Any] = {"q": "criteria", "domain": domain, "count": page_size}
        if paginate:
            params["start"] = start
        resp = client.get(f"{base}/memberSnapshotData", params=params, headers=headers)
        if never_error and resp.status_code >= 400:
            logger.warning("LinkedIn snapshot domain=%s skipped: HTTP %s", domain, resp.status_code)
            break
        resp.raise_for_status()
        data = resp.json()
        elements = extract_elements(data)
        if not elements:
            break
        batch = flatten_snapshot_payload(data)
        all_rows.extend(batch)
        if not paginate:
            break
        start += page_size
    return all_rows


def fetch_member_changelog(
    client: httpx.Client,
    *,
    base: str,
    headers: Dict[str, str],
) -> List[Dict[str, Any]]:
    resp = client.get(
        f"{base}/memberChangeLogs",
        params={"q": "memberAndApplication"},
        headers=headers,
    )
    resp.raise_for_status()
    data = resp.json()
    elements = data.get("elements") if isinstance(data, dict) else []
    return [e for e in elements if isinstance(e, dict)]


def parse_ugc_posts_from_snapshot(records: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for post in records:
        share_link = str(post.get("ShareLink") or "")
        post_id = extract_urn_from_link(share_link) or share_link or slug(str(post.get("Date") or utc_now().isoformat()))
        published = parse_iso_datetime(post.get("Date")) or utc_now()
        results.append(
            {
                "id": str(post_id),
                "author": "me",
                "content": str(post.get("ShareCommentary") or ""),
                "url": share_link,
                "published_at": published,
                "processed": 0,
            }
        )
    return results


def parse_ugc_posts_from_changelog(elements: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for element in elements:
        activity = element.get("activity") or {}
        post_id = element.get("resourceId") or element.get("id") or ""
        if not post_id:
            continue
        content = ""
        for key in ("com.linkedin.ugc.ShareContent", "com.linkedin.share.ShareContent"):
            share_content = (activity.get("specificContent") or {}).get(key) or {}
            commentary = share_content.get("shareCommentary") or {}
            if commentary.get("text"):
                content = str(commentary["text"])
                break
        published_ms = (
            (activity.get("created") or {}).get("time")
            or activity.get("firstPublishedAt")
            or element.get("processedAt")
            or element.get("capturedAt")
        )
        published = parse_iso_datetime(published_ms) or utc_now()
        resource_uri = element.get("resourceUri") or ""
        url = f"https://www.linkedin.com{resource_uri}" if resource_uri else ""
        results.append(
            {
                "id": str(post_id),
                "author": str(activity.get("author") or element.get("actor") or ""),
                "content": content,
                "url": url,
                "published_at": published,
                "processed": 0,
            }
        )
    return results


def parse_ugc_posts(snapshot_records: List[Dict[str, Any]], changelog_elements: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    by_id: Dict[str, Dict[str, Any]] = {}
    for row in parse_ugc_posts_from_changelog(changelog_elements):
        by_id[row["id"]] = row
    for row in parse_ugc_posts_from_snapshot(snapshot_records):
        by_id.setdefault(row["id"], row)
    return list(by_id.values())


def parse_all_comments(records: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    updated = utc_now()
    for action in records:
        link = str(action.get("Link") or "")
        date_val = str(action.get("Date") or "")
        message = str(action.get("Message") or "")
        post_id = extract_urn_from_link(link) or "unknown"
        published = parse_iso_datetime(date_val.replace(" ", "T") + "Z" if date_val and "T" not in date_val else date_val)
        if published is None:
            published = utc_now()
        row_id = f"{post_id}_comment_{slug(date_val, max_len=60)}"
        results.append(
            {
                "id": row_id,
                "post_id": post_id,
                "author": "me",
                "content": message,
                "published_at": published,
                "updated_at": updated,
                "processed": 0,
            }
        )
    return results


def parse_all_likes(records: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    updated = utc_now()
    for action in records:
        link = str(action.get("Link") or "")
        date_val = str(action.get("Date") or "")
        post_id = extract_urn_from_link(link) or "unknown"
        published = parse_iso_datetime(date_val.replace(" ", "T") + "Z" if date_val and "T" not in date_val else date_val)
        if published is None:
            published = utc_now()
        row_id = f"{post_id}_like_{slug(date_val, max_len=60)}"
        results.append(
            {
                "id": row_id,
                "post_id": post_id,
                "author": "me",
                "published_at": published,
                "updated_at": updated,
                "processed": 0,
            }
        )
    return results


def parse_invitations(
    records: Iterable[Dict[str, Any]],
    *,
    dedupe: bool,
    include_updated_at: bool = False,
) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    seen: Set[str] = set()
    updated = utc_now()
    for invite in records:
        to_name = str(invite.get("To") or "")
        from_name = str(invite.get("From") or "")
        direction = str(invite.get("Direction") or "")
        inviter_profile_url = str(invite.get("inviterProfileUrl") or "")
        invitee_profile_url = str(invite.get("inviteeProfileUrl") or "")
        message = invite.get("Message")
        sent_at = parse_iso_datetime(invite.get("Sent At")) or utc_now()
        target = invitee_profile_url if direction == "OUTGOING" else inviter_profile_url
        profile_slug = target.split("/in/")[1] if target and "/in/" in target else (target or "unknown")
        row_id = f"{direction.lower()}_{slug(profile_slug)}_{slug(sent_at.isoformat(), max_len=60)}"
        if dedupe and row_id in seen:
            continue
        if dedupe:
            seen.add(row_id)
        row = {
            "id": row_id,
            "to_name": to_name,
            "from_name": from_name,
            "direction": direction,
            "inviter_profile_url": inviter_profile_url,
            "invitee_profile_url": invitee_profile_url,
            "message": str(message) if message is not None else None,
            "sent_at": sent_at,
            "processed": 0,
        }
        if include_updated_at:
            row["updated_at"] = updated
        results.append(row)
    return results


def parse_messages(records: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for msg in records:
        conversation_id = str(msg.get("CONVERSATION ID") or "")
        date_str = msg.get("DATE") or ""
        sender_profile_url = str(msg.get("SENDER PROFILE URL") or "")
        sent_at = parse_iso_datetime(date_str) or utc_now()
        sender_slug = sender_profile_url.split("/in/")[1] if "/in/" in sender_profile_url else (sender_profile_url or "unknown")
        row_id = f"{conversation_id}_{slug(sent_at.isoformat(), max_len=60)}_{slug(sender_slug)}"
        results.append(
            {
                "id": row_id,
                "conversation_id": conversation_id,
                "sender_name": str(msg.get("FROM") or ""),
                "recipient_name": str(msg.get("TO") or ""),
                "sender_profile_url": sender_profile_url,
                "recipient_profile_urls": str(msg.get("RECIPIENT PROFILE URLS") or ""),
                "subject": str(msg.get("SUBJECT") or ""),
                "content": str(msg.get("CONTENT") or ""),
                "folder": str(msg.get("FOLDER") or ""),
                "sent_at": sent_at,
                "processed": 0,
            }
        )
    return results


def parse_connections(records: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    updated = utc_now()
    for conn in records:
        first_name = str(conn.get("First Name") or "")
        last_name = str(conn.get("Last Name") or "")
        company = str(conn.get("Company") or "")
        position = str(conn.get("Position") or "")
        email_address = conn.get("Email Address")
        url = str(conn.get("URL") or "")
        connected_at = parse_iso_datetime(conn.get("Connected On")) or utc_now()
        profile_slug = url.split("/in/")[1] if "/in/" in url else (url or "unknown")
        row_id = f"{slug(profile_slug)}_connection_{slug(connected_at.isoformat(), max_len=60)}"
        results.append(
            {
                "id": row_id,
                "first_name": first_name,
                "last_name": last_name,
                "profile_url": url,
                "email_address": str(email_address) if email_address else None,
                "company": company,
                "position": position,
                "connected_at": connected_at,
                "updated_at": updated,
                "processed": 0,
            }
        )
    return results


def parse_following(records: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    updated = utc_now()
    for conn in records:
        url = str(conn.get("URL") or conn.get("Url") or conn.get("Profile URL") or "")
        followed_raw = (
            conn.get("Followed On")
            or conn.get("Date")
            or conn.get("Followed Date")
            or conn.get("Followed At")
        )
        followed_at = parse_iso_datetime(followed_raw) or utc_now()
        org = conn.get("Organization") or conn.get("Organization Name") or conn.get("Company Name")
        name_parts = f"{conn.get('First Name') or ''} {conn.get('Last Name') or ''}".strip()
        entity_name = str(org or name_parts or conn.get("Name") or "")
        entity_type = str(
            conn.get("Type")
            or ("Organization" if org else "Member")
        )
        profile_slug = "unknown"
        if url:
            if "/in/" in url:
                profile_slug = url.split("/in/")[1]
            elif "/company/" in url:
                profile_slug = url.split("/company/")[1]
            else:
                profile_slug = url
        row_id = f"{slug(profile_slug)}_following_{slug(followed_at.isoformat(), max_len=60)}"
        results.append(
            {
                "id": row_id,
                "entity_name": entity_name,
                "profile_url": url,
                "type": entity_type,
                "followed_at": followed_at,
                "updated_at": updated,
                "processed": 0,
            }
        )
    return results


def parse_searches(records: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    updated = utc_now()
    for search in records:
        query_text = str(
            search.get("Search Query")
            or search.get("Query")
            or search.get("Query String")
            or search.get("Text")
            or ""
        )
        searched_raw = search.get("Search Date") or search.get("Date") or search.get("Timestamp") or search.get("Time")
        searched_at = parse_iso_datetime(searched_raw) or utc_now()
        query_slug = slug(query_text.lower(), max_len=50)
        row_id = f"search_{slug(searched_at.isoformat(), max_len=60)}_{query_slug}"
        results.append(
            {
                "id": row_id,
                "query_text": query_text,
                "searched_at": searched_at,
                "updated_at": updated,
                "processed": 0,
            }
        )
    return results


def parse_social_action_comments(elements: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for element in elements:
        if element.get("resourceName") != "socialActions/comments":
            continue
        activity = element.get("activity") or {}
        message = activity.get("message") or {}
        content = str(message.get("text") or "")
        post_id = "unknown"
        if activity.get("object"):
            post_id = str(activity["object"])
        elif element.get("resourceUri"):
            match = re.search(r"/socialActions/(urn:li:[a-zA-Z0-9_]+:[0-9]+)/comments", str(element["resourceUri"]))
            if match:
                post_id = match.group(1)
        row_id = str(element.get("resourceId") or element.get("id") or f"{post_id}_comment_{element.get('capturedAt')}")
        author = str(element.get("actor") or activity.get("actor") or "me")
        published_ms = (activity.get("created") or {}).get("time") or element.get("capturedAt") or element.get("processedAt")
        published = parse_iso_datetime(published_ms) or utc_now()
        results.append(
            {
                "id": row_id,
                "post_id": post_id,
                "author": author,
                "content": content,
                "published_at": published,
                "processed": 0,
            }
        )
    return results


def parse_social_action_likes(elements: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for element in elements:
        if element.get("resourceName") != "socialActions/likes":
            continue
        activity = element.get("activity") or {}
        post_id = "unknown"
        if activity.get("object"):
            post_id = str(activity["object"])
        elif element.get("resourceId"):
            post_id = str(element["resourceId"])
        elif element.get("resourceUri"):
            match = re.search(r"/socialActions/(urn:li:[a-zA-Z0-9_]+:[0-9]+)/likes", str(element["resourceUri"]))
            if match:
                post_id = match.group(1)
        author = str(element.get("actor") or activity.get("actor") or "me")
        row_id = str(element.get("id") or element.get("activityId") or f"{post_id}_like_{author}")
        published_ms = (activity.get("created") or {}).get("time") or element.get("capturedAt") or element.get("processedAt")
        published = parse_iso_datetime(published_ms) or utc_now()
        results.append(
            {
                "id": row_id,
                "post_id": post_id,
                "author": author,
                "published_at": published,
                "processed": 0,
            }
        )
    return results


def parse_job_applications(records: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    updated = utc_now()
    for app in records:
        company = str(app.get("Company Name") or app.get("Company") or "")
        title = str(app.get("Job Title") or app.get("Title") or app.get("JobTitle") or "")
        date_raw = app.get("Date") or app.get("Application Date")
        application_date = parse_iso_datetime(date_raw) or utc_now()
        status = str(app.get("Status") or app.get("Application Status") or "APPLIED")
        job_url = str(app.get("Job Link") or app.get("Link") or app.get("Url") or app.get("JobUrl") or "")
        row_id = (
            f"job_app_{slug(application_date.isoformat(), max_len=60)}_"
            f"{slug(company.lower(), max_len=30)}_{slug(title.lower(), max_len=30)}"
        )
        results.append(
            {
                "id": row_id,
                "company_name": company,
                "job_title": title,
                "application_date": application_date,
                "status": status,
                "job_url": job_url,
                "updated_at": updated,
                "processed": 0,
            }
        )
    return results


def parse_job_seeker_preferences(records: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for pref in records:
        date_raw = pref.get("Date") or pref.get("Updated At")
        updated_at = parse_iso_datetime(date_raw) or utc_now()
        row_id = f"pref_{slug(updated_at.isoformat(), max_len=60)}"
        results.append(
            {
                "id": row_id,
                "dream_companies": join_pref_value(pref.get("Dream Companies") or pref.get("DreamCompanies")),
                "job_titles": join_pref_value(pref.get("Job Titles") or pref.get("JobTitles")),
                "locations": join_pref_value(pref.get("Locations") or pref.get("Preferred Locations")),
                "job_types": join_pref_value(pref.get("Job Types") or pref.get("JobTypes")),
                "industries": join_pref_value(pref.get("Industries") or pref.get("Preferred Industries")),
                "company_sizes": join_pref_value(pref.get("Company Sizes") or pref.get("CompanySizes")),
                "activity_level": join_pref_value(
                    pref.get("Activity Level") or pref.get("ActivityLevel") or pref.get("Job Search Status")
                ),
                "updated_at": updated_at,
                "processed": 0,
            }
        )
    return results



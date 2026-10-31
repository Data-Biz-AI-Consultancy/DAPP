"""LinkedIn Member Data Portability API → MotherDuck `s_linkedin` (no Postgres staging)."""

from __future__ import annotations

import os
import sys
import time
from typing import Any, Dict, List, Tuple

import dlt
import httpx

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from linkedin_portability import (
    api_base,
    api_version,
    fetch_member_changelog,
    fetch_member_snapshot,
    linkedin_headers,
    parse_all_comments,
    parse_all_likes,
    parse_connections,
    parse_following,
    parse_invitations,
    parse_job_applications,
    parse_job_seeker_preferences,
    parse_messages,
    parse_searches,
    parse_social_action_comments,
    parse_social_action_likes,
    parse_ugc_posts,
    require_access_token,
)
from utils import create_motherduck_pipeline, setup_logging

logger = setup_logging("ingest-linkedin")

os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"


def collect_linkedin_rows(
    client: httpx.Client,
    *,
    base: str,
    headers: Dict[str, str],
    page_size: int,
    request_delay: float,
) -> Tuple[
    List[Dict[str, Any]],
    List[Dict[str, Any]],
    List[Dict[str, Any]],
    List[Dict[str, Any]],
    List[Dict[str, Any]],
    List[Dict[str, Any]],
    List[Dict[str, Any]],
    List[Dict[str, Any]],
    List[Dict[str, Any]],
    List[Dict[str, Any]],
    List[Dict[str, Any]],
    List[Dict[str, Any]],
    List[Dict[str, Any]],
]:
    def pause() -> None:
        if request_delay > 0:
            time.sleep(request_delay)

    changelog = fetch_member_changelog(client, base=base, headers=headers)
    pause()

    ugc_snapshot = fetch_member_snapshot(
        client,
        base=base,
        headers=headers,
        domain="MEMBER_SHARE_INFO",
        paginate=False,
        page_size=page_size,
    )
    ugc_posts = parse_ugc_posts(ugc_snapshot, changelog)
    pause()

    all_comments = parse_all_comments(
        fetch_member_snapshot(client, base=base, headers=headers, domain="ALL_COMMENTS", page_size=page_size)
    )
    pause()

    all_likes = parse_all_likes(
        fetch_member_snapshot(client, base=base, headers=headers, domain="ALL_LIKES", page_size=page_size)
    )
    pause()

    invitations = parse_invitations(
        fetch_member_snapshot(client, base=base, headers=headers, domain="INVITATIONS", page_size=page_size),
        dedupe=True,
    )
    pause()

    all_invitations = parse_invitations(
        fetch_member_snapshot(
            client,
            base=base,
            headers=headers,
            domain="INVITATIONS",
            paginate=True,
            page_size=page_size,
            never_error=True,
        ),
        dedupe=True,
        include_updated_at=True,
    )
    pause()

    messages = parse_messages(
        fetch_member_snapshot(client, base=base, headers=headers, domain="INBOX", page_size=page_size)
    )
    pause()

    connections = parse_connections(
        fetch_member_snapshot(client, base=base, headers=headers, domain="CONNECTIONS", page_size=page_size)
    )
    pause()

    following = parse_following(
        fetch_member_snapshot(client, base=base, headers=headers, domain="MEMBER_FOLLOWING", page_size=page_size)
    )
    pause()

    searches = parse_searches(
        fetch_member_snapshot(client, base=base, headers=headers, domain="SEARCHES", page_size=page_size)
    )
    pause()

    social_action_comments = parse_social_action_comments(changelog)
    social_action_likes = parse_social_action_likes(changelog)

    job_applications = parse_job_applications(
        fetch_member_snapshot(
            client,
            base=base,
            headers=headers,
            domain="JOB_APPLICATIONS",
            paginate=True,
            page_size=page_size,
            never_error=True,
        )
    )
    pause()

    job_seeker_preferences = parse_job_seeker_preferences(
        fetch_member_snapshot(
            client,
            base=base,
            headers=headers,
            domain="JOB_SEEKER_PREFERENCES",
            paginate=True,
            page_size=page_size,
            never_error=True,
        )
    )

    return (
        ugc_posts,
        social_action_likes,
        social_action_comments,
        all_comments,
        all_likes,
        invitations,
        all_invitations,
        messages,
        connections,
        following,
        searches,
        job_applications,
        job_seeker_preferences,
    )


def run_ingestion():
    os.environ["SCHEMA__MAX_TABLE_NESTING"] = "0"
    token = require_access_token()
    base = api_base()
    page_size = int(os.getenv("LINKEDIN_SNAPSHOT_PAGE_SIZE", "100"))
    request_delay = float(os.getenv("LINKEDIN_REQUEST_DELAY_SEC", "0.25"))
    logger.info(
        "LinkedIn Member Data Portability → MotherDuck (base=%s version=%s page_size=%s)",
        base,
        api_version(),
        page_size,
    )

    with httpx.Client(timeout=60.0) as client:
        headers = linkedin_headers(token)
        rows = collect_linkedin_rows(
            client,
            base=base,
            headers=headers,
            page_size=page_size,
            request_delay=request_delay,
        )

    (
        ugc_posts,
        social_action_likes,
        social_action_comments,
        all_comments,
        all_likes,
        invitations,
        all_invitations,
        messages,
        connections,
        following,
        searches,
        job_applications,
        job_seeker_preferences,
    ) = rows

    @dlt.resource(name="ugc_posts", write_disposition="merge", primary_key="id")
    def ugc_posts_resource():
        yield from ugc_posts

    @dlt.resource(name="social_action_likes", write_disposition="merge", primary_key="id")
    def social_action_likes_resource():
        yield from social_action_likes

    @dlt.resource(name="social_action_comments", write_disposition="merge", primary_key="id")
    def social_action_comments_resource():
        yield from social_action_comments

    @dlt.resource(name="all_comments", write_disposition="merge", primary_key="id")
    def all_comments_resource():
        yield from all_comments

    @dlt.resource(name="all_likes", write_disposition="merge", primary_key="id")
    def all_likes_resource():
        yield from all_likes

    @dlt.resource(name="invitations", write_disposition="merge", primary_key="id")
    def invitations_resource():
        yield from invitations

    @dlt.resource(name="all_invitations", write_disposition="merge", primary_key="id")
    def all_invitations_resource():
        yield from all_invitations

    @dlt.resource(name="messages", write_disposition="merge", primary_key="id")
    def messages_resource():
        yield from messages

    @dlt.resource(name="connections", write_disposition="merge", primary_key="id")
    def connections_resource():
        yield from connections

    @dlt.resource(name="following", write_disposition="merge", primary_key="id")
    def following_resource():
        yield from following

    @dlt.resource(name="searches", write_disposition="merge", primary_key="id")
    def searches_resource():
        yield from searches

    @dlt.resource(name="job_applications", write_disposition="merge", primary_key="id")
    def job_applications_resource():
        yield from job_applications

    @dlt.resource(name="job_seeker_preferences", write_disposition="merge", primary_key="id")
    def job_seeker_preferences_resource():
        yield from job_seeker_preferences

    pipeline = create_motherduck_pipeline(
        pipeline_name="linkedin_ingestion",
        dataset_name="s_linkedin",
    )
    load_info = pipeline.run(
        [
            ugc_posts_resource,
            social_action_likes_resource,
            social_action_comments_resource,
            all_comments_resource,
            all_likes_resource,
            invitations_resource,
            all_invitations_resource,
            messages_resource,
            connections_resource,
            following_resource,
            searches_resource,
            job_applications_resource,
            job_seeker_preferences_resource,
        ]
    )
    logger.info("LinkedIn ingestion completed:\n%s", load_info)


if __name__ == "__main__":
    run_ingestion()

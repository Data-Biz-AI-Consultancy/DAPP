"""LLM episodic extract: staging text → episodic.memory_events."""

from __future__ import annotations

import json
import logging
import os
import time
from datetime import datetime, timezone
from typing import Any, Mapping

from sqlalchemy import text

from src.ai.memory.errors import LlmNotConfiguredError, MemoryStoreError, UnknownSourceError
from src.ai.memory.llm import chat_json, require_openai_api_key
from src.ai.memory.sources import MEMORY_SOURCES, normalize_sources, staging_text
from src.utils.db_clients import get_vector_db_engine

logger = logging.getLogger("dapp.memory.episodic")

_HARD_ROW_CAP = 50
_SYSTEM = (
    "You extract discrete events / touchpoints from source text. "
    "Return JSON only with key \"events\": a list of objects with keys "
    "event_name (string), event_description (string), "
    "event_timestamp (ISO-8601 string or null), actors (list of strings), "
    "outcome (string or null). If nothing happened, return {\"events\": []}."
)


def run_episodic_job(
    sources: list[str] | None = None,
    limit: int | None = None,
) -> dict:
    """Extract events from staging rows that do not yet have episodic rows."""
    require_openai_api_key()
    chosen = normalize_sources(sources)
    capped = _row_limit(limit)
    started = time.perf_counter()
    engine = get_vector_db_engine()
    written = 0
    scanned = 0
    try:
        with engine.connect() as conn:
            pending = _select_pending(conn, chosen, capped)
        scanned = sum(len(rows) for rows in pending.values())
        for source, rows in pending.items():
            for row in rows:
                written += _extract_row(engine, source, row)
        return {
            "status": "success",
            "detail": f"Extracted {written} events from {scanned} staging rows.",
            "events_written": written,
            "rows_scanned": scanned,
            "duration_seconds": round(time.perf_counter() - started, 3),
            "limit": capped,
        }
    except (LlmNotConfiguredError, UnknownSourceError, MemoryStoreError):
        raise
    except Exception as exc:
        logger.warning("episodic job failed: %s", type(exc).__name__)
        raise MemoryStoreError("Memory episodic job failed") from exc
    finally:
        engine.dispose()


def _row_limit(override: int | None) -> int:
    raw = (os.getenv("MEMORY_EPISODIC_MAX_ROWS") or "50").strip() or "50"
    try:
        configured = int(raw)
    except ValueError:
        configured = _HARD_ROW_CAP
    configured = max(1, min(configured, _HARD_ROW_CAP))
    if override is None:
        return configured
    try:
        requested = int(override)
    except (TypeError, ValueError):
        return configured
    return max(1, min(requested, configured))


def _select_pending(conn, sources: list[str], capped: int) -> dict[str, list[Mapping]]:
    remaining = capped
    pending: dict[str, list[Mapping]] = {source: [] for source in sources}
    for source in sources:
        if remaining <= 0:
            break
        if source not in MEMORY_SOURCES:
            raise UnknownSourceError(f"Unknown memory source: {source}")
        title_sql = (
            "s.title AS title"
            if source != "linkedin_posts"
            else "NULL::varchar AS title"
        )
        rows = conn.execute(
            text(
                f"""
                SELECT
                    s.content_hash,
                    s.id,
                    {title_sql},
                    s.content,
                    s.cleaned_content,
                    s.category
                FROM staging.{source} AS s
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM episodic.memory_events AS e
                    WHERE e.source_table = :source_table
                      AND e.source_id = s.content_hash
                )
                ORDER BY s.created_at NULLS LAST
                LIMIT :limit
                """
            ),
            {"source_table": source, "limit": remaining},
        ).mappings()
        found = [dict(row) for row in rows]
        pending[source] = found
        remaining -= len(found)
    return pending


def _extract_row(engine, source: str, row: Mapping) -> int:
    body = staging_text(row)
    if not body:
        return 0
    content_hash = str(row.get("content_hash") or "")
    if not content_hash:
        return 0
    payload = chat_json(
        _SYSTEM,
        f"source_table={source}\nsource_id={content_hash}\n\nTEXT:\n{body[:12000]}",
    )
    events = payload.get("events")
    if not isinstance(events, list):
        events = []
    written = 0
    with engine.connect() as conn:
        with conn.begin():
            for event in events:
                if not isinstance(event, dict):
                    continue
                event_name = str(event.get("event_name") or "").strip()
                event_description = str(event.get("event_description") or "").strip()
                if not event_name or not event_description:
                    continue
                actors = _actors(event.get("actors"))
                outcome = event.get("outcome")
                outcome_text = None if outcome is None else str(outcome).strip() or None
                conn.execute(
                    text(
                        """
                        INSERT INTO episodic.memory_events (
                            event_name, event_description, event_timestamp,
                            actors, source_table, source_id, outcome
                        )
                        VALUES (
                            :event_name, :event_description, :event_timestamp,
                            CAST(:actors AS jsonb), :source_table, :source_id, :outcome
                        )
                        """
                    ),
                    {
                        "event_name": event_name[:255],
                        "event_description": event_description,
                        "event_timestamp": _parse_timestamp(event.get("event_timestamp")),
                        "actors": json.dumps(actors),
                        "source_table": source,
                        "source_id": content_hash,
                        "outcome": outcome_text,
                    },
                )
                written += 1
            if written == 0:
                conn.execute(
                    text(
                        """
                        INSERT INTO episodic.memory_events (
                            event_name, event_description, event_timestamp,
                            actors, source_table, source_id, outcome
                        )
                        VALUES (
                            :event_name, :event_description, :event_timestamp,
                            CAST(:actors AS jsonb), :source_table, :source_id, :outcome
                        )
                        """
                    ),
                    {
                        "event_name": "(none)",
                        "event_description": "No events extracted.",
                        "event_timestamp": None,
                        "actors": json.dumps([]),
                        "source_table": source,
                        "source_id": content_hash,
                        "outcome": None,
                    },
                )
    return written


def _actors(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text_value = str(value).strip()
    return [text_value] if text_value else []


def _parse_timestamp(value: Any) -> datetime | None:
    if value is None:
        return None
    text_value = str(value).strip()
    if not text_value:
        return None
    try:
        if text_value.endswith("Z"):
            text_value = text_value[:-1] + "+00:00"
        parsed = datetime.fromisoformat(text_value)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed
    except ValueError:
        return None

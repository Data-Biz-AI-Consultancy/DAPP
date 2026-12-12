"""LLM distill: staging text → fact.memory_facts."""

from __future__ import annotations

import logging
import os
import time
from typing import Any, Mapping

from sqlalchemy import text

from src.ai.memory.errors import LlmNotConfiguredError, MemoryStoreError, UnknownSourceError
from src.ai.memory.llm import chat_json, require_openai_api_key
from src.ai.memory.sources import MEMORY_SOURCES, normalize_sources, staging_text
from src.utils.db_clients import get_vector_db_engine

logger = logging.getLogger("dapp.memory.distill")

_HARD_ROW_CAP = 50
_SYSTEM = (
    "You extract durable entity facts from source text for a knowledge base. "
    "Return JSON only with key \"facts\": a list of objects with keys "
    "entity_name (string), entity_type (string), fact_details (string), "
    "confidence (number 0-1). If nothing durable, return {\"facts\": []}."
)


def run_distill_job(
    sources: list[str] | None = None,
    limit: int | None = None,
) -> dict:
    """Extract facts from staging rows that do not yet have fact rows."""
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
                written += _distill_row(engine, source, row)
        return {
            "status": "success",
            "detail": f"Distilled {written} facts from {scanned} staging rows.",
            "facts_written": written,
            "rows_scanned": scanned,
            "duration_seconds": round(time.perf_counter() - started, 3),
            "limit": capped,
        }
    except (LlmNotConfiguredError, UnknownSourceError, MemoryStoreError):
        raise
    except Exception as exc:
        logger.warning("distill job failed: %s", type(exc).__name__)
        raise MemoryStoreError("Memory distill job failed") from exc
    finally:
        engine.dispose()


def _row_limit(override: int | None) -> int:
    raw = (os.getenv("MEMORY_DISTILL_MAX_ROWS") or "50").strip() or "50"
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
                    FROM fact.memory_facts AS f
                    WHERE f.source_table = :source_table
                      AND f.source_id = s.content_hash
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


def _distill_row(engine, source: str, row: Mapping) -> int:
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
    facts = payload.get("facts")
    if not isinstance(facts, list):
        facts = []
    written = 0
    with engine.connect() as conn:
        with conn.begin():
            for fact in facts:
                if not isinstance(fact, dict):
                    continue
                entity_name = str(fact.get("entity_name") or "").strip()
                entity_type = str(fact.get("entity_type") or "").strip() or "unknown"
                fact_details = str(fact.get("fact_details") or "").strip()
                if not entity_name or not fact_details:
                    continue
                confidence = _confidence(fact.get("confidence"))
                conn.execute(
                    text(
                        """
                        INSERT INTO fact.memory_facts (
                            entity_name, entity_type, fact_details,
                            source_table, source_id, confidence
                        )
                        VALUES (
                            :entity_name, :entity_type, :fact_details,
                            :source_table, :source_id, :confidence
                        )
                        """
                    ),
                    {
                        "entity_name": entity_name[:255],
                        "entity_type": entity_type[:100],
                        "fact_details": fact_details,
                        "source_table": source,
                        "source_id": content_hash,
                        "confidence": confidence,
                    },
                )
                written += 1
            if written == 0:
                # Marker row so we do not re-scan endlessly when the model finds nothing.
                conn.execute(
                    text(
                        """
                        INSERT INTO fact.memory_facts (
                            entity_name, entity_type, fact_details,
                            source_table, source_id, confidence
                        )
                        VALUES (
                            :entity_name, :entity_type, :fact_details,
                            :source_table, :source_id, :confidence
                        )
                        """
                    ),
                    {
                        "entity_name": "(none)",
                        "entity_type": "empty_extract",
                        "fact_details": "No durable facts extracted.",
                        "source_table": source,
                        "source_id": content_hash,
                        "confidence": 0,
                    },
                )
    return written


def _confidence(value: Any) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return max(0.0, min(1.0, number))

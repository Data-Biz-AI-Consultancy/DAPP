"""Allowlisted VectorDB memory sources (staging + embedding table pairs)."""

from __future__ import annotations

from typing import Mapping

from src.ai.memory.errors import UnknownSourceError

# Table name in both staging and embeddings. Identifiers are never taken
# from caller input; SQL is built only from this map.
MEMORY_SOURCES: tuple[str, ...] = (
    "notion_pages",
    "substack_posts",
    "linkedin_posts",
    "agent_memories",
)

DEFAULT_SEARCH_SOURCES: list[str] = list(MEMORY_SOURCES)

# Extra columns normalized to a shared shape for the embed job.
_SOURCE_EXTRAS: dict[str, str] = {
    "notion_pages": (
        "s.database_id AS database_id, "
        "NULL::varchar AS author, "
        "NULL::varchar AS feed_name"
    ),
    "substack_posts": (
        "NULL::varchar AS database_id, "
        "s.author AS author, "
        "s.feed_name AS feed_name"
    ),
    "linkedin_posts": (
        "NULL::varchar AS database_id, "
        "s.author AS author, "
        "NULL::varchar AS feed_name"
    ),
    "agent_memories": (
        "NULL::varchar AS database_id, "
        "NULL::varchar AS author, "
        "NULL::varchar AS feed_name"
    ),
}


def normalize_sources(sources: list[str] | None) -> list[str]:
    """Return a de-duplicated allowlisted source list (default: all sources)."""
    chosen = list(MEMORY_SOURCES if sources is None else sources)
    unknown = [name for name in chosen if name not in MEMORY_SOURCES]
    if unknown:
        allowed = ", ".join(MEMORY_SOURCES)
        raise UnknownSourceError(
            f"Unknown memory source(s): {', '.join(unknown)}. Allowed: {allowed}"
        )
    seen: set[str] = set()
    ordered: list[str] = []
    for name in chosen:
        if name not in seen:
            seen.add(name)
            ordered.append(name)
    return ordered


def pending_select_sql(source: str) -> str:
    """SQL for unprocessed staging rows, or rows whose embedding is missing."""
    if source not in _SOURCE_EXTRAS:
        raise UnknownSourceError(f"Unknown memory source: {source}")
    extra = _SOURCE_EXTRAS[source]
    # linkedin_posts has no title column.
    title_sql = "s.title AS title" if source != "linkedin_posts" else "NULL::varchar AS title"
    return f"""
        SELECT
            s.content_hash,
            s.id,
            {title_sql},
            s.content,
            s.cleaned_content,
            s.category,
            s.processed,
            {extra}
        FROM staging.{source} AS s
        WHERE COALESCE(s.processed, 0) = 0
           OR NOT EXISTS (
                SELECT 1
                FROM embeddings.{source} AS e
                WHERE e.metadata->>'content_hash' = s.content_hash
           )
        ORDER BY s.created_at NULLS LAST
        LIMIT :limit
    """


def staging_text(row: Mapping) -> str:
    """Text sent to the embedder. Prefer cleaned content, keep the title."""
    title = str(row.get("title") or "").strip()
    body = str(row.get("cleaned_content") or row.get("content") or "").strip()
    if title and body and body != title:
        return f"{title}\n\n{body}"
    return body or title


def staging_metadata(source: str, row: Mapping) -> dict:
    """JSONB metadata. ``id`` feeds the generated ``source_id`` column."""
    content_hash = str(row.get("content_hash") or "")
    source_id = str(row.get("id") or content_hash)
    meta: dict = {
        "id": source_id,
        "content_hash": content_hash,
        "source": source,
    }
    for key in ("title", "category", "author", "database_id", "feed_name"):
        value = row.get(key)
        if value in (None, ""):
            continue
        if isinstance(value, (str, int, float, bool)):
            meta[key] = value
        else:
            meta[key] = str(value)
    return meta

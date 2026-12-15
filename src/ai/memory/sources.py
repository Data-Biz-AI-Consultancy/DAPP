"""Allowlisted memory sources (staging + embedding pairs on the lake)."""

from __future__ import annotations

from typing import Mapping

from src.ai.memory.errors import UnknownSourceError

# Logical source name under hermes/.../memories/embeddings/{source}/
MEMORY_SOURCES: tuple[str, ...] = ("agent_memories",)

DEFAULT_SEARCH_SOURCES: list[str] = list(MEMORY_SOURCES)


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


def staging_text(row: Mapping) -> str:
    """Text sent to the embedder. Prefer cleaned content, keep the title."""
    title = str(row.get("title") or "").strip()
    body = str(row.get("cleaned_content") or row.get("content") or "").strip()
    if title and body and body != title:
        return f"{title}\n\n{body}"
    return body or title


def staging_metadata(source: str, row: Mapping) -> dict:
    """Metadata stored alongside an embedding object."""
    content_hash = str(row.get("content_hash") or "")
    source_id = str(row.get("id") or content_hash)
    meta: dict = {
        "id": source_id,
        "content_hash": content_hash,
        "source": source,
    }
    for key in (
        "title",
        "category",
        "author",
        "database_id",
        "feed_name",
        "ingested_by",
        "ingested_by_name",
    ):
        value = row.get(key)
        if value in (None, ""):
            continue
        if isinstance(value, (str, int, float, bool)):
            meta[key] = value
        else:
            meta[key] = str(value)
    return meta

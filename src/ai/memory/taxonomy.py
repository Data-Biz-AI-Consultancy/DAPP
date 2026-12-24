"""Closed memory taxonomy for `/memory` ingest and search."""

from __future__ import annotations

from src.ai.memory.errors import UnknownTaxonomyError

MEMORY_TAXONOMY: tuple[str, ...] = (
    "episodic",
    "semantic",
    "procedural",
    "sensory",
)


def normalize_taxonomy(value: object | None, *, required: bool = False) -> str | None:
    """Return a canonical taxonomy label, or None when omitted."""
    if value is None:
        if required:
            raise UnknownTaxonomyError("taxonomy is required")
        return None
    text = str(value).strip().lower()
    if not text:
        if required:
            raise UnknownTaxonomyError("taxonomy is required")
        return None
    if text not in MEMORY_TAXONOMY:
        allowed = ", ".join(MEMORY_TAXONOMY)
        raise UnknownTaxonomyError(
            f"Unknown memory taxonomy: {value!r}. Allowed: {allowed}"
        )
    return text


def normalize_category(value: object | None) -> str | None:
    """Return a free-form category label, or None when omitted."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    return text[:255]

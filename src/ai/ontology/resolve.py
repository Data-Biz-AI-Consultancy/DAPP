"""Query grounding against the instance vocabulary and table mappings."""

from __future__ import annotations

from typing import Any

from src.ai.ontology.factory import get_ontology_store
from src.ai.ontology.matching import compact, ground_query
from src.ai.ontology.store import OntologyStore


def resolve_query(
    query: str | None,
    instance_id: str | None = None,
    store: OntologyStore | None = None,
) -> dict[str, Any]:
    """Ground ``query`` and attach mappings for matched concepts.

    Store failures are raised to the caller. An empty vocabulary yields empty
    concepts. Search may catch store errors and continue without grounding.
    """
    chosen = store or get_ontology_store()
    text = (query or "").strip()
    index = chosen.load_index(instance_id)
    concepts = [item.as_dict() for item in ground_query(text, index)]
    names = {compact(item["canonical_name"]) for item in concepts}
    mappings = []
    if names:
        for row in chosen.list_mappings(instance_id):
            if compact(str(row.get("concept") or "")) in names:
                mappings.append(row)
    return {"query": text, "concepts": concepts, "mappings": mappings}


def grounding_for_search(
    query: str | None, instance_id: str | None = None
) -> list[dict[str, Any]]:
    """Best-effort grounding for memory search. Failures yield an empty list."""
    try:
        return list(resolve_query(query, instance_id).get("concepts") or [])
    except Exception:
        return []

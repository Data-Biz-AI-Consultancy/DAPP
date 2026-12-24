"""Knowledge-map payload over stored memory embeddings. HTTP never sees vectors."""

from __future__ import annotations

from collections import Counter
from typing import Any
from uuid import UUID

import numpy as np

from src.ai.hermes_layout import resolve_instance_id
from src.ai.memory.cluster import choose_k, kmeans_labels, pca_2d
from src.ai.memory.errors import MemoryStoreError, UnknownTaxonomyError
from src.ai.memory.lake_store import get_memory_store
from src.ai.memory.taxonomy import normalize_taxonomy
from src.ai.search.cosine import cosine_similarity

MAP_CAP = 2000
NEIGHBOR_LIMIT = 8
SHARED_CONCEPT_LIMIT = 8
_PREVIEW = 8


def primary_type(row: dict[str, Any]) -> str:
    """First ontology tag, else category, else Untagged."""
    for item in row.get("ontology_concepts") or []:
        text = str(item).strip()
        if text:
            return text
    category = str(row.get("category") or "").strip()
    return category or "Untagged"


def knowledge_map(*, taxonomy: str | None = None) -> dict[str, Any]:
    """Build the explorer map for the current Hermes instance."""
    chosen = normalize_taxonomy(taxonomy)
    store = get_memory_store()
    try:
        rows = _list_for_map(store, taxonomy=chosen, limit=MAP_CAP + 1)
    except (UnknownTaxonomyError, MemoryStoreError):
        raise
    except Exception as exc:
        raise MemoryStoreError("Memory store read failed") from exc
    truncated = len(rows) > MAP_CAP
    rows = rows[:MAP_CAP]
    usable = [row for row in rows if _vector(row)]
    usable.sort(key=lambda row: str(row.get("id") or ""))
    payload = {
        "status": "success",
        "instance_id": _instance_id(store),
        "memory_count": len(usable),
        "shown_count": len(usable),
        "truncated": truncated,
        "taxonomy": chosen,
        "domains": [],
    }
    if not usable:
        return payload
    matrix = np.asarray([_vector(row) for row in usable], dtype=np.float64)
    coords = pca_2d(matrix)
    domain_k = choose_k(len(usable), lo=1 if len(usable) < 3 else 2, hi=8)
    domain_labels = kmeans_labels(matrix, domain_k)
    domains = []
    for domain_index in range(int(domain_labels.max()) + 1 if len(usable) else 0):
        members = [
            (row, coords[i])
            for i, row in enumerate(usable)
            if int(domain_labels[i]) == domain_index
        ]
        if not members:
            continue
        domains.append(_domain_node(domain_index, members))
    payload["domains"] = domains
    return payload


def get_memory(memory_id: str) -> dict[str, Any]:
    """Return one memory for the Face side panel. No embedding."""
    row = _load_row(memory_id)
    if row is None:
        raise MemoryStoreError("Memory not found")
    return _public_memory(row)


def memory_neighbors(memory_id: str, *, limit: int = NEIGHBOR_LIMIT) -> dict[str, Any]:
    """Cosine neighbors plus memories that share a concept tag."""
    row = _load_row(memory_id)
    if row is None:
        raise MemoryStoreError("Memory not found")
    vector = _vector(row)
    if not vector:
        raise MemoryStoreError("Memory embedding is missing")
    store = get_memory_store()
    capped = max(1, min(int(limit), 24))
    cosine_hits = _neighbor_search(store, str(row["id"]), vector, capped)
    shared = _shared_concept_hits(store, row, capped)
    return {
        "status": "success",
        "id": str(row["id"]),
        "neighbors": [_public_hit(item) for item in cosine_hits],
        "shared_concepts": [_public_hit(item) for item in shared],
    }


def _domain_node(
    domain_index: int,
    members: list[tuple[dict[str, Any], np.ndarray]],
) -> dict[str, Any]:
    rows = [row for row, _xy in members]
    domain_id = f"domain-{domain_index}"
    label = _cluster_label(rows, domain_index)
    sub_members = members
    if len(members) >= 3:
        sub_k = choose_k(len(members), lo=2, hi=4)
        local = np.asarray(
            [_vector(row) for row, _xy in members],
            dtype=np.float64,
        )
        sub_labels = kmeans_labels(local, sub_k, seed=11 + domain_index)
    else:
        sub_labels = np.zeros(len(members), dtype=int)
    subdomains = []
    for sub_index in range(int(sub_labels.max()) + 1):
        group = [
            members[i]
            for i in range(len(members))
            if int(sub_labels[i]) == sub_index
        ]
        if not group:
            continue
        subdomains.append(_subdomain_node(domain_id, sub_index, group, label))
    x, y, r = _blob([xy for _row, xy in members])
    types = sorted({primary_type(row) for row in rows})
    return {
        "id": domain_id,
        "label": label,
        "summary": _summary(len(rows), types),
        "memory_count": len(rows),
        "x": x,
        "y": y,
        "r": r,
        "subdomains": subdomains,
    }


def _subdomain_node(
    domain_id: str,
    sub_index: int,
    members: list[tuple[dict[str, Any], np.ndarray]],
    domain_label: str,
) -> dict[str, Any]:
    rows = [row for row, _xy in members]
    sub_id = f"{domain_id}-sub-{sub_index}"
    label = _cluster_label(rows, sub_index) if len(rows) > 1 else domain_label
    grouped: dict[str, list[tuple[dict[str, Any], np.ndarray]]] = {}
    for row, xy in members:
        grouped.setdefault(primary_type(row), []).append((row, xy))
    types = []
    for type_label in sorted(grouped):
        types.append(_type_node(sub_id, type_label, grouped[type_label]))
    x, y, r = _blob([xy for _row, xy in members])
    return {
        "id": sub_id,
        "label": label,
        "summary": _summary(len(rows), [item["label"] for item in types]),
        "memory_count": len(rows),
        "x": x,
        "y": y,
        "r": r,
        "types": types,
    }


def _type_node(
    sub_id: str,
    label: str,
    members: list[tuple[dict[str, Any], np.ndarray]],
) -> dict[str, Any]:
    memories = []
    for row, xy in members:
        item = _public_preview(row)
        item["x"] = float(xy[0])
        item["y"] = float(xy[1])
        memories.append(item)
    memories.sort(key=lambda item: str(item.get("title") or item.get("id") or ""))
    x, y, r = _blob([xy for _row, xy in members])
    return {
        "id": f"{sub_id}:{_slug(label)}",
        "label": label,
        "summary": f"{len(members)} memories typed as {label}.",
        "memory_count": len(members),
        "x": x,
        "y": y,
        "r": r,
        "memories": memories,
        "preview": [item["title"] for item in memories[:_PREVIEW]],
    }


def _cluster_label(rows: list[dict[str, Any]], index: int) -> str:
    votes: list[str] = []
    for row in rows:
        category = str(row.get("category") or "").strip()
        if category:
            votes.append(category)
        for concept in row.get("ontology_concepts") or []:
            text = str(concept).strip()
            if text:
                votes.append(text)
    if votes:
        return Counter(votes).most_common(1)[0][0]
    return f"Memory group {index + 1}"


def _summary(count: int, types: list[str]) -> str:
    shown = ", ".join(types[:3]) if types else "untagged memories"
    extra = f" and {len(types) - 3} more types" if len(types) > 3 else ""
    noun = "memory" if count == 1 else "memories"
    return f"{count} {noun}. Types: {shown}{extra}."


def _blob(points: list[np.ndarray]) -> tuple[float, float, float]:
    if not points:
        return 0.0, 0.0, 0.08
    xs = [float(point[0]) for point in points]
    ys = [float(point[1]) for point in points]
    radius = 0.08 + 0.035 * (len(points) ** 0.5)
    return sum(xs) / len(xs), sum(ys) / len(ys), min(radius, 0.45)


def _list_for_map(store, *, taxonomy: str | None, limit: int) -> list[dict[str, Any]]:
    helper = getattr(store, "list_for_map", None)
    if callable(helper):
        return helper(taxonomy=taxonomy, limit=limit)
    rows = store.list_embeddings("agent_memories")
    if taxonomy:
        rows = [row for row in rows if row.get("taxonomy") == taxonomy]
    rows.sort(key=lambda row: str(row.get("created_at") or ""), reverse=True)
    return rows[:limit]


def _neighbor_search(
    store, memory_id: str, vector: list[float], limit: int
) -> list[dict[str, Any]]:
    helper = getattr(store, "neighbor_search", None)
    if callable(helper):
        return helper(memory_id, vector, limit)
    hits = []
    for row in store.list_embeddings("agent_memories"):
        if str(row.get("id") or "") == memory_id:
            continue
        other = _vector(row)
        if not other:
            continue
        item = dict(row)
        item["score"] = cosine_similarity(vector, other)
        hits.append(item)
    hits.sort(key=lambda item: (-float(item.get("score") or 0.0), str(item.get("id"))))
    return hits[:limit]


def _shared_concept_hits(store, row: dict[str, Any], limit: int) -> list[dict[str, Any]]:
    concepts = [
        str(item).strip().lower()
        for item in (row.get("ontology_concepts") or [])
        if str(item).strip()
    ]
    if not concepts:
        return []
    wanted = set(concepts)
    hits = []
    for other in _list_for_map(store, taxonomy=None, limit=MAP_CAP):
        other_id = str(other.get("id") or "")
        if other_id == str(row.get("id") or ""):
            continue
        tags = {
            str(item).strip().lower()
            for item in (other.get("ontology_concepts") or [])
            if str(item).strip()
        }
        if wanted & tags:
            hits.append(other)
        if len(hits) >= limit:
            break
    return hits


def _load_row(memory_id: str) -> dict[str, Any] | None:
    try:
        parsed = str(UUID(str(memory_id).strip()))
    except (TypeError, ValueError):
        return None
    store = get_memory_store()
    row = store.get_staging(parsed)
    if row is None:
        return None
    if not _vector(row):
        embedded = _embedding_row(store, parsed)
        if embedded:
            row = dict(row)
            row["embedding"] = embedded.get("embedding")
            row.setdefault("title", embedded.get("title") or row.get("title"))
    return row


def _embedding_row(store, memory_id: str) -> dict[str, Any] | None:
    for item in store.list_embeddings("agent_memories"):
        if str(item.get("id") or "") == memory_id:
            return item
    return None


def _public_memory(row: dict[str, Any]) -> dict[str, Any]:
    metadata = row.get("metadata") or {}
    if not isinstance(metadata, dict):
        metadata = {"value": str(metadata)}
    title = str(row.get("title") or metadata.get("title") or "").strip()
    return {
        "status": "success",
        "id": str(row.get("id") or ""),
        "title": title,
        "content": None if row.get("content") is None else str(row.get("content")),
        "category": row.get("category"),
        "taxonomy": row.get("taxonomy"),
        "ontology_concepts": list(row.get("ontology_concepts") or []),
        "metadata": metadata,
        "primary_type": primary_type(row),
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


def _public_preview(row: dict[str, Any]) -> dict[str, Any]:
    metadata = row.get("metadata") or {}
    title = str(row.get("title") or "").strip()
    if not title and isinstance(metadata, dict):
        title = str(metadata.get("title") or "").strip()
    return {
        "id": str(row.get("id") or ""),
        "title": title or "Untitled memory",
        "category": row.get("category"),
        "taxonomy": row.get("taxonomy"),
        "ontology_concepts": list(row.get("ontology_concepts") or []),
        "primary_type": primary_type(row),
    }


def _public_hit(row: dict[str, Any]) -> dict[str, Any]:
    item = _public_preview(row)
    if row.get("score") is not None:
        item["score"] = float(row.get("score") or 0.0)
    item["content"] = None if row.get("content") is None else str(row.get("content"))
    return item


def _vector(row: dict[str, Any]) -> list[float] | None:
    raw = row.get("embedding")
    if not isinstance(raw, list) or not raw:
        return None
    try:
        return [float(item) for item in raw]
    except (TypeError, ValueError):
        return None


def _instance_id(store) -> str:
    return str(getattr(store, "instance_id", None) or resolve_instance_id())


def _slug(label: str) -> str:
    compact = "".join(ch.lower() if ch.isalnum() else "-" for ch in label).strip("-")
    return compact or "untagged"

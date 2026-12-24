"""HTTP agent memory ingest → pgvector memories (embed on ingest)."""

from __future__ import annotations

import hashlib
import logging
import time
from typing import Any, Mapping
from uuid import UUID, uuid4

from src.ai.memory.embeddings import encode_texts
from src.ai.memory.errors import EmbeddingDimError, MemoryStoreError, UnknownTaxonomyError
from src.ai.memory.lake_store import get_memory_store
from src.ai.memory.sources import staging_metadata
from src.ai.memory.taxonomy import normalize_category, normalize_taxonomy
from src.ai.ontology.errors import OntologyValidationError
from src.ai.ontology.validation import normalize_ontology_concepts
from src.lake.errors import LakeNotConfiguredError

logger = logging.getLogger("dapp.memory.ingest")

AGENT_SOURCE = "agent_memories"
_MAX_ITEMS = 50
_MAX_CONTENT_CHARS = 32_000


def content_hash_for(content: str, ingested_by: str) -> str:
    """Stable sha256 of actor + normalized content (batch de-dupe key)."""
    normalized = content.strip()
    actor = ingested_by.strip()
    return hashlib.sha256(f"{actor}\0{normalized}".encode("utf-8")).hexdigest()


def ingest_memories(
    items: list[Mapping[str, Any]],
    embed: bool = True,
    *,
    ingested_by: str | None = None,
    ingested_by_name: str | None = None,
) -> dict:
    """Upsert agent memories and write required embeddings."""
    if not embed:
        raise MemoryStoreError("embedding is required")
    prepared = _prepare_items(
        items,
        default_ingested_by=ingested_by,
        default_ingested_by_name=ingested_by_name,
    )
    if not prepared:
        raise MemoryStoreError("No valid memory items to ingest")

    started = time.perf_counter()
    store = get_memory_store()
    ingested = 0
    embedded = 0
    try:
        embedded = _embed_prepared(store, prepared)
        ingested = len(prepared)
        return {
            "status": "success",
            "detail": f"Ingested {ingested} memories, embedded {embedded}.",
            "ingested": ingested,
            "embedded": embedded,
            "duration_seconds": round(time.perf_counter() - started, 3),
        }
    except (
        MemoryStoreError,
        EmbeddingDimError,
        LakeNotConfiguredError,
        UnknownTaxonomyError,
        OntologyValidationError,
    ):
        raise
    except Exception as exc:
        logger.warning("memory ingest failed: %s", type(exc).__name__)
        raise MemoryStoreError("Memory ingest failed") from exc


def _prepare_items(
    items: list[Mapping[str, Any]],
    *,
    default_ingested_by: str | None,
    default_ingested_by_name: str | None,
) -> list[dict[str, Any]]:
    if not items:
        return []
    if len(items) > _MAX_ITEMS:
        raise MemoryStoreError(f"At most {_MAX_ITEMS} items per ingest call")

    prepared: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()
    for raw in items:
        content = str(raw.get("content") or "").strip()
        if not content:
            continue
        if len(content) > _MAX_CONTENT_CHARS:
            raise MemoryStoreError(
                f"content exceeds {_MAX_CONTENT_CHARS} characters per item"
            )
        actor_id = _require_actor_field(
            raw.get("ingested_by") or default_ingested_by,
            field="ingested_by",
        )
        actor_name = _require_actor_field(
            raw.get("ingested_by_name") or default_ingested_by_name,
            field="ingested_by_name",
        )
        title = _require_actor_field(raw.get("title"), field="title")
        if len(title) > 1024:
            title = title[:1024]
        category = normalize_category(raw.get("category"))
        taxonomy = normalize_taxonomy(raw.get("taxonomy"), required=True)
        try:
            ontology_concepts = normalize_ontology_concepts(
                raw.get("ontology_concepts")
            )
        except OntologyValidationError as exc:
            raise MemoryStoreError(str(exc)) from exc
        row_id = _memory_id(raw.get("id"))
        metadata = raw.get("metadata")
        if metadata is None:
            metadata = {}
        if not isinstance(metadata, dict):
            raise MemoryStoreError("metadata must be an object")
        digest = content_hash_for(content, actor_id)
        if digest in seen_hashes:
            continue
        seen_hashes.add(digest)
        prepared.append(
            {
                "id": row_id,
                "title": title,
                "content": content,
                "category": category,
                "taxonomy": taxonomy,
                "ontology_concepts": ontology_concepts,
                "metadata": metadata,
                "ingested_by": actor_id,
                "ingested_by_name": actor_name,
                "content_hash": digest,
            }
        )
    return prepared


def _memory_id(value: Any) -> str:
    if value is None or str(value).strip() == "":
        return str(uuid4())
    try:
        return str(UUID(str(value).strip()))
    except (TypeError, ValueError) as exc:
        raise MemoryStoreError("id must be a UUID") from exc


def _require_actor_field(value: Any, *, field: str) -> str:
    text_value = _optional_str(value, max_len=1024 if field == "title" else 255)
    if not text_value:
        raise MemoryStoreError(f"{field} is required")
    return text_value


def _optional_str(value: Any, *, max_len: int) -> str | None:
    if value is None:
        return None
    text_value = str(value).strip()
    if not text_value:
        return None
    return text_value[:max_len]


def _embed_prepared(store, prepared: list[dict[str, Any]]) -> int:
    texts = []
    for item in prepared:
        title = item["title"]
        body = item["content"]
        if title and body and body != title:
            texts.append(f"{title}\n\n{body}")
        else:
            texts.append(body)
    vectors = encode_texts(texts)
    if len(vectors) != len(prepared):
        raise MemoryStoreError("Embedder returned an unexpected number of vectors")

    count = 0
    for item, vector, content in zip(prepared, vectors, texts):
        meta = staging_metadata(AGENT_SOURCE, item)
        extra = item.get("metadata") or {}
        if isinstance(extra, dict):
            for key, value in extra.items():
                if key in meta:
                    continue
                if isinstance(value, (str, int, float, bool)) or value is None:
                    meta[key] = value
                else:
                    meta[key] = str(value)
        row = dict(item)
        row["metadata"] = meta
        row["embedding"] = vector
        store.put_staging(row)
        store.put_embedding(
            AGENT_SOURCE,
            {
                "id": item["id"],
                "content": item["content"],
                "category": item.get("category"),
                "taxonomy": item.get("taxonomy"),
                "ontology_concepts": item.get("ontology_concepts") or [],
                "metadata": meta,
                "embedding": vector,
            },
        )
        store.mark_staging_processed(item["id"])
        count += 1
    return count

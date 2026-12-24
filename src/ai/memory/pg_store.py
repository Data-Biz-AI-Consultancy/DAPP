"""pgvector-backed Hermes memory store (``memories.agent_memories``)."""

from __future__ import annotations

import json
import logging
from datetime import date, datetime
from typing import Any, Iterator

from sqlalchemy import text

from src.ai.hermes_layout import resolve_instance_id
from src.ai.memory.embeddings import parse_pgvector, to_pgvector
from src.ai.memory.errors import MemoryStoreError
from src.ai.vectordb.bootstrap import ensure_schema
from src.utils.db_clients import get_vector_db_engine

logger = logging.getLogger("dapp.memory.pg")

_SELECT = """
    SELECT id, title, content, category, taxonomy, metadata, ontology_concepts,
           ingested_by, ingested_by_name, embedding::text AS embedding,
           created_at, updated_at
    FROM memories.agent_memories
"""


def _as_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if isinstance(value, str) and value.strip():
        data = json.loads(value)
        if isinstance(data, dict):
            return data
    return {}


def _as_list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, str) and value.strip():
        data = json.loads(value)
        if isinstance(data, list):
            return data
    return []


def _row(mapping: Any) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in dict(mapping).items():
        if key == "instance_id":
            continue
        if isinstance(value, (datetime, date)):
            out[key] = value.isoformat()
        elif key == "embedding":
            out[key] = parse_pgvector(value) if value is not None else None
        elif key == "metadata":
            out[key] = _as_dict(value)
        elif key == "ontology_concepts":
            out[key] = _as_list(value)
        elif key == "id":
            out[key] = str(value)
        else:
            out[key] = value
    return out


class PostgresMemoryStore:
    """Dedicated pgvector store for Hermes memories."""

    def __init__(self, instance_id: str | None = None) -> None:
        self.instance_id = resolve_instance_id(instance_id)
        ensure_schema()

    def _engine(self):
        return get_vector_db_engine()

    def put_staging(self, row: dict[str, Any]) -> dict[str, Any]:
        entry = dict(row)
        row_id = str(entry.get("id") or entry.get("content_hash"))
        title = str(entry.get("title") or "").strip()
        if not title:
            raise MemoryStoreError("title is required")
        taxonomy = str(entry.get("taxonomy") or "").strip()
        if not taxonomy:
            raise MemoryStoreError("taxonomy is required")
        vector = entry.get("embedding")
        if not vector:
            raise MemoryStoreError("embedding is required")
        try:
            literal = to_pgvector([float(item) for item in vector])
        except Exception as exc:
            raise MemoryStoreError("Memory embedding is invalid") from exc
        payload = {
            "instance_id": self.instance_id,
            "id": row_id,
            "title": title,
            "content": entry.get("content"),
            "category": entry.get("category"),
            "taxonomy": taxonomy,
            "metadata": json.dumps(entry.get("metadata") or {}),
            "ontology_concepts": json.dumps(entry.get("ontology_concepts") or []),
            "ingested_by": entry.get("ingested_by"),
            "ingested_by_name": entry.get("ingested_by_name"),
            "embedding": literal,
        }
        try:
            with self._engine().begin() as conn:
                conn.execute(
                    text(
                        """
                        INSERT INTO memories.agent_memories (
                            instance_id, id, title, content,
                            category, taxonomy, metadata, ontology_concepts,
                            ingested_by, ingested_by_name, embedding
                        ) VALUES (
                            :instance_id, CAST(:id AS uuid), :title, :content,
                            :category, :taxonomy, CAST(:metadata AS jsonb),
                            CAST(:ontology_concepts AS jsonb), :ingested_by,
                            :ingested_by_name, CAST(:embedding AS vector)
                        )
                        ON CONFLICT (instance_id, id) DO UPDATE SET
                            title = EXCLUDED.title,
                            content = EXCLUDED.content,
                            category = EXCLUDED.category,
                            taxonomy = EXCLUDED.taxonomy,
                            metadata = EXCLUDED.metadata,
                            ontology_concepts = EXCLUDED.ontology_concepts,
                            ingested_by = EXCLUDED.ingested_by,
                            ingested_by_name = EXCLUDED.ingested_by_name,
                            embedding = EXCLUDED.embedding,
                            updated_at = NOW()
                        """
                    ),
                    payload,
                )
        except Exception as exc:
            logger.warning("memory put failed: %s", type(exc).__name__)
            raise MemoryStoreError("Memory store write failed") from exc
        entry["id"] = row_id
        entry.setdefault("content_hash", row_id)
        return entry

    def get_staging(self, content_hash: str) -> dict[str, Any] | None:
        rows = self._fetch(
            _SELECT + " WHERE instance_id = :instance_id AND id = CAST(:id AS uuid)",
            {"id": content_hash},
        )
        return rows[0] if rows else None

    def list_staging(self, *, limit: int | None = None) -> list[dict[str, Any]]:
        return self._fetch(
            _SELECT + " WHERE instance_id = :instance_id ORDER BY created_at NULLS LAST",
            {},
            limit=limit,
        )

    def list_for_map(
        self, *, taxonomy: str | None = None, limit: int | None = None
    ) -> list[dict[str, Any]]:
        sql = _SELECT + " WHERE instance_id = :instance_id"
        params: dict[str, Any] = {}
        if taxonomy:
            sql += " AND taxonomy = :taxonomy"
            params["taxonomy"] = taxonomy
        sql += " ORDER BY created_at DESC NULLS LAST, id DESC"
        return self._fetch(sql, params, limit=limit)

    def neighbor_search(
        self, memory_id: str, vector: list[float], limit: int
    ) -> list[dict[str, Any]]:
        literal = to_pgvector(vector)
        try:
            with self._engine().connect() as conn:
                rows = conn.execute(
                    text(
                        """
                        SELECT
                            id,
                            title,
                            content,
                            category,
                            taxonomy,
                            metadata,
                            ontology_concepts,
                            (1 - (embedding <=> CAST(:query_vec AS vector))) AS score
                        FROM memories.agent_memories
                        WHERE instance_id = :instance_id
                          AND id <> CAST(:exclude_id AS uuid)
                        ORDER BY embedding <=> CAST(:query_vec AS vector)
                        LIMIT :limit
                        """
                    ),
                    {
                        "instance_id": self.instance_id,
                        "query_vec": literal,
                        "exclude_id": str(memory_id),
                        "limit": max(1, int(limit)),
                    },
                ).mappings()
                hits = []
                for row in rows:
                    item = _row(row)
                    item["source"] = "agent_memories"
                    item["score"] = float(item.get("score") or 0.0)
                    hits.append(item)
                return hits
        except MemoryStoreError:
            raise
        except Exception as exc:
            logger.warning("memory neighbor search failed: %s", type(exc).__name__)
            raise MemoryStoreError("Memory search failed") from exc

    def mark_staging_processed(self, content_hash: str) -> None:
        return None

    def put_embedding(self, source: str, row: dict[str, Any]) -> dict[str, Any]:
        if source != "agent_memories":
            raise MemoryStoreError(f"Unknown memory source: {source}")
        entry = dict(row)
        entry["source"] = source
        vector = entry.get("embedding") or []
        try:
            literal = to_pgvector([float(item) for item in vector])
        except Exception as exc:
            raise MemoryStoreError("Memory embedding is invalid") from exc
        try:
            with self._engine().begin() as conn:
                result = conn.execute(
                    text(
                        """
                        UPDATE memories.agent_memories
                        SET embedding = CAST(:embedding AS vector),
                            updated_at = NOW()
                        WHERE instance_id = :instance_id AND id = CAST(:id AS uuid)
                        """
                    ),
                    {
                        "instance_id": self.instance_id,
                        "id": str(entry["id"]),
                        "embedding": literal,
                    },
                )
                if result.rowcount == 0:
                    raise MemoryStoreError("Memory row missing for embedding")
        except MemoryStoreError:
            raise
        except Exception as exc:
            logger.warning("memory put_embedding failed: %s", type(exc).__name__)
            raise MemoryStoreError("Memory store write failed") from exc
        return entry

    def list_embeddings(
        self, source: str, *, limit: int | None = None
    ) -> list[dict[str, Any]]:
        if source != "agent_memories":
            raise MemoryStoreError(f"Unknown memory source: {source}")
        rows = self._fetch(
            _SELECT
            + " WHERE instance_id = :instance_id ORDER BY id",
            {},
            limit=limit,
        )
        for row in rows:
            row["source"] = source
        return rows

    def search_embeddings(
        self,
        source: str,
        query: list[float],
        limit: int,
        category: str | None = None,
        taxonomy: str | None = None,
        concept: str | None = None,
    ) -> list[dict[str, Any]]:
        if source != "agent_memories":
            raise MemoryStoreError(f"Unknown memory source: {source}")
        literal = to_pgvector(query)
        category_clause = "AND category = :category" if category else ""
        taxonomy_clause = "AND taxonomy = :taxonomy" if taxonomy else ""
        concept_clause = (
            "AND EXISTS ("
            "SELECT 1 FROM jsonb_array_elements_text("
            "COALESCE(ontology_concepts, '[]'::jsonb)"
            ") AS concept_tag(val) WHERE lower(concept_tag.val) = lower(:concept)"
            ")"
            if concept
            else ""
        )
        try:
            with self._engine().connect() as conn:
                rows = conn.execute(
                    text(
                        f"""
                        SELECT
                            id,
                            content,
                            category,
                            taxonomy,
                            metadata,
                            ontology_concepts,
                            (1 - (embedding <=> CAST(:query_vec AS vector))) AS score
                        FROM memories.agent_memories
                        WHERE instance_id = :instance_id
                          {category_clause}
                          {taxonomy_clause}
                          {concept_clause}
                        ORDER BY embedding <=> CAST(:query_vec AS vector)
                        LIMIT :limit
                        """
                    ),
                    {
                        "instance_id": self.instance_id,
                        "query_vec": literal,
                        "limit": int(limit),
                        "category": category,
                        "taxonomy": taxonomy,
                        "concept": concept,
                    },
                ).mappings()
                hits = []
                for row in rows:
                    item = _row(row)
                    item["source"] = source
                    item["score"] = float(item.get("score") or 0.0)
                    hits.append(item)
                return hits
        except MemoryStoreError:
            raise
        except Exception as exc:
            logger.warning("memory search failed: %s", type(exc).__name__)
            raise MemoryStoreError("Memory search failed") from exc

    def put_fact(self, row: dict[str, Any]) -> dict[str, Any]:
        return dict(row)

    def list_facts(self, *, limit: int | None = None) -> list[dict[str, Any]]:
        return []

    def facts_for_source(
        self, source_table: str, source_id: str
    ) -> list[dict[str, Any]]:
        return []

    def put_event(self, row: dict[str, Any]) -> dict[str, Any]:
        return dict(row)

    def list_events(self, *, limit: int | None = None) -> list[dict[str, Any]]:
        return []

    def events_for_source(
        self, source_table: str, source_id: str
    ) -> list[dict[str, Any]]:
        return []

    def iter_export(self, table: str) -> Iterator[dict[str, Any]]:
        if table in {"memories", "staging", "embeddings"}:
            yield from self.list_staging()
        else:
            raise MemoryStoreError(f"Unknown export table: {table}")

    def _fetch(
        self,
        sql: str,
        params: dict[str, Any],
        *,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        bound = dict(params)
        bound["instance_id"] = self.instance_id
        statement = sql
        if limit is not None:
            statement = f"{sql.rstrip()} LIMIT :limit"
            bound["limit"] = max(0, int(limit))
        try:
            with self._engine().connect() as conn:
                rows = conn.execute(text(statement), bound).mappings()
                return [_row(row) for row in rows]
        except Exception as exc:
            logger.warning("memory read failed: %s", type(exc).__name__)
            raise MemoryStoreError("Memory store read failed") from exc

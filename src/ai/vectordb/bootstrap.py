"""Ensure database ``dapp`` has schema ``memories`` and ``agent_memories``."""

from __future__ import annotations

import logging
import threading

from sqlalchemy import text

from src.ai.memory.errors import MemoryStoreError, redact
from src.ai.vectordb.schema import RETIRED_SCHEMA_RESET, SCHEMA_STATEMENTS
from src.utils.db_clients import get_vector_db_engine

logger = logging.getLogger("dapp.vectordb.bootstrap")

_lock = threading.Lock()
_ready = False


def schema_ready() -> bool:
    return _ready


def reset_schema_ready() -> None:
    """Clear the in-process bootstrap flag (tests)."""
    global _ready
    with _lock:
        _ready = False


def ensure_schema() -> None:
    """Create ``memories.agent_memories`` and drop retired leftovers."""
    global _ready
    if _ready:
        return
    with _lock:
        if _ready:
            return
        engine = get_vector_db_engine()
        try:
            with engine.begin() as conn:
                if (
                    _legacy_agent_memories_columns(conn)
                    or _legacy_required_shape(conn)
                    or _retired_taxonomy_labels(conn)
                ):
                    logger.warning(
                        "legacy agent_memories shape detected; recreating table "
                        "(fresh re-ingest, no historical migrate)"
                    )
                    conn.execute(
                        text("DROP TABLE IF EXISTS memories.agent_memories CASCADE")
                    )
                for statement in SCHEMA_STATEMENTS:
                    conn.execute(text(statement))
                _ensure_freeform_category(conn)
                _ensure_taxonomy_column(conn)
                _ensure_ontology_concepts_column(conn)
                _normalize_taxonomy_values(conn)
                _ensure_taxonomy_check(conn)
                if _retired_schemas_present(conn) or _public_schema_present(conn):
                    logger.warning(
                        "retired memories leftovers detected; dropping them "
                        "(fresh re-ingest, no historical migrate)"
                    )
                    for statement in RETIRED_SCHEMA_RESET:
                        conn.execute(text(statement))
                _drop_retired_alembic(conn)
        except Exception as exc:
            logger.warning("vectordb schema bootstrap failed: %s", redact(exc))
            raise MemoryStoreError(
                "Memory store schema bootstrap failed"
            ) from exc
        _ready = True
        logger.info("pgvector memories schema ready")


def _drop_retired_alembic(conn) -> None:
    row = conn.execute(
        text("SELECT 1 FROM pg_catalog.pg_namespace WHERE nspname = 'extensions'")
    ).first()
    if row is not None:
        conn.execute(text("DROP TABLE IF EXISTS extensions.alembic_version"))


def _ensure_freeform_category(conn) -> None:
    """Drop the closed category CHECK and restore VARCHAR(255)."""
    conn.execute(
        text(
            """
            ALTER TABLE memories.agent_memories
                DROP CONSTRAINT IF EXISTS agent_memories_category_check
            """
        )
    )
    conn.execute(
        text(
            """
            ALTER TABLE memories.agent_memories
                ALTER COLUMN category TYPE VARCHAR(255)
            """
        )
    )


def _ensure_taxonomy_column(conn) -> None:
    conn.execute(
        text(
            """
            ALTER TABLE memories.agent_memories
                ADD COLUMN IF NOT EXISTS taxonomy VARCHAR(32)
            """
        )
    )


def _ensure_ontology_concepts_column(conn) -> None:
    conn.execute(
        text(
            """
            ALTER TABLE memories.agent_memories
                ADD COLUMN IF NOT EXISTS ontology_concepts JSONB
            """
        )
    )


def _normalize_taxonomy_values(conn) -> None:
    """Lowercase leftover taxonomy labels so the CHECK can apply."""
    conn.execute(
        text(
            """
            UPDATE memories.agent_memories
            SET taxonomy = lower(btrim(taxonomy)),
                updated_at = NOW()
            WHERE taxonomy IS NOT NULL
              AND taxonomy <> lower(btrim(taxonomy))
              AND lower(btrim(taxonomy)) IN ('episodic', 'semantic', 'procedural', 'sensory')
            """
        )
    )


def _ensure_taxonomy_check(conn) -> None:
    row = conn.execute(
        text(
            """
            SELECT pg_get_constraintdef(c.oid)
            FROM pg_catalog.pg_constraint c
            JOIN pg_catalog.pg_class t ON t.oid = c.conrelid
            JOIN pg_catalog.pg_namespace n ON n.oid = t.relnamespace
            WHERE n.nspname = 'memories'
              AND t.relname = 'agent_memories'
              AND c.conname = 'agent_memories_taxonomy_check'
            """
        )
    ).first()
    current = str(row[0]) if row is not None else ""
    expected = ("episodic", "semantic", "procedural", "sensory")
    stale = row is not None and (
        any(label not in current for label in expected)
        or "'fact'" in current
        or "'event'" in current
        or "IS NULL" in current
    )
    if stale:
        conn.execute(
            text(
                """
                ALTER TABLE memories.agent_memories
                    DROP CONSTRAINT IF EXISTS agent_memories_taxonomy_check
                """
            )
        )
        row = None
    if row is None:
        conn.execute(
            text(
                """
                ALTER TABLE memories.agent_memories
                    ADD CONSTRAINT agent_memories_taxonomy_check
                    CHECK (taxonomy IN ('episodic', 'semantic', 'procedural', 'sensory'))
                """
            )
        )


def _retired_taxonomy_labels(conn) -> bool:
    """True when leftover rows still use a retired taxonomy label."""
    column = conn.execute(
        text(
            """
            SELECT 1
            FROM information_schema.columns
            WHERE table_schema = 'memories'
              AND table_name = 'agent_memories'
              AND column_name = 'taxonomy'
            """
        )
    ).first()
    if column is None:
        return False
    row = conn.execute(
        text(
            """
            SELECT 1
            FROM memories.agent_memories
            WHERE taxonomy IS NOT NULL
              AND lower(btrim(taxonomy)) NOT IN ('episodic', 'semantic', 'procedural', 'sensory')
            LIMIT 1
            """
        )
    ).first()
    return row is not None


def _legacy_required_shape(conn) -> bool:
    """True when id/title/taxonomy/embedding do not match the required contract."""
    rows = conn.execute(
        text(
            """
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'memories'
              AND table_name = 'agent_memories'
              AND column_name IN ('id', 'title', 'taxonomy', 'embedding')
            """
        )
    ).mappings()
    shape = {str(row["column_name"]): row for row in rows}
    if not shape:
        return False
    id_col = shape.get("id") or {}
    title_col = shape.get("title") or {}
    taxonomy_col = shape.get("taxonomy") or {}
    embedding_col = shape.get("embedding") or {}
    return (
        str(id_col.get("data_type") or "") != "uuid"
        or str(title_col.get("is_nullable") or "") != "NO"
        or str(taxonomy_col.get("is_nullable") or "") != "NO"
        or str(embedding_col.get("is_nullable") or "") != "NO"
    )


def _legacy_agent_memories_columns(conn) -> bool:
    rows = conn.execute(
        text(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'memories'
              AND table_name = 'agent_memories'
              AND column_name IN ('caller_id', 'cleaned_content')
            """
        )
    ).fetchall()
    return bool(rows)


def _public_schema_present(conn) -> bool:
    row = conn.execute(
        text("SELECT 1 FROM pg_catalog.pg_namespace WHERE nspname = 'public'")
    ).first()
    return row is not None


def _retired_schemas_present(conn) -> bool:
    row = conn.execute(
        text(
            """
            SELECT 1
            FROM information_schema.schemata
            WHERE schema_name IN ('staging', 'embeddings', 'fact', 'episodic')
            LIMIT 1
            """
        )
    ).first()
    return row is not None


def vector_extension_present() -> bool:
    """True when the ``vector`` extension is installed on database ``dapp``."""
    engine = get_vector_db_engine()
    try:
        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT 1 FROM pg_catalog.pg_extension WHERE extname = 'vector'")
            ).first()
        return row is not None
    except Exception as exc:
        logger.warning("vector extension check failed: %s", redact(type(exc).__name__))
        return False

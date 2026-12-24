"""Idempotent pgvector memories schema (fresh store; no historical migrate).

Live memories live in ``memories.agent_memories`` on database ``dapp``.
The ``vector`` extension lives in schema ``memories``. ``public`` is dropped.
Extra schemas from the retired VectorDB (staging / embeddings / fact / episodic)
are dropped. ``id`` is UUID. ``title`` and 768-d ``embedding`` are required.
``category`` is optional free-form. ``taxonomy`` is required and must be
``episodic``, ``semantic``, ``procedural``, or ``sensory``.
``ontology_concepts`` is optional JSONB.
"""

from __future__ import annotations

from src.ai.memory.embeddings import EMBEDDING_DIM

# Retired multi-schema VectorDB leftovers. Safe after the single-table store is in place.
RETIRED_SCHEMA_RESET: tuple[str, ...] = (
    "DROP SCHEMA IF EXISTS staging CASCADE",
    "DROP SCHEMA IF EXISTS embeddings CASCADE",
    "DROP SCHEMA IF EXISTS fact CASCADE",
    "DROP SCHEMA IF EXISTS episodic CASCADE",
)

SCHEMA_STATEMENTS: tuple[str, ...] = (
    "CREATE SCHEMA IF NOT EXISTS memories",
    "SET LOCAL search_path TO memories",
    """
    DO $$
    DECLARE
        ext_schema text;
    BEGIN
        SELECT n.nspname INTO ext_schema
        FROM pg_extension e
        JOIN pg_namespace n ON n.oid = e.extnamespace
        WHERE e.extname = 'vector';
        IF ext_schema IS NULL THEN
            CREATE EXTENSION vector SCHEMA memories;
        ELSIF ext_schema <> 'memories' THEN
            ALTER EXTENSION vector SET SCHEMA memories;
        END IF;
    END $$
    """,
    f"""
    CREATE TABLE IF NOT EXISTS memories.agent_memories (
        instance_id VARCHAR(255) NOT NULL DEFAULT 'default',
        id UUID NOT NULL,
        title VARCHAR(1024) NOT NULL,
        content TEXT NOT NULL,
        category VARCHAR(255),
        taxonomy VARCHAR(32) NOT NULL,
        metadata JSONB,
        ontology_concepts JSONB,
        ingested_by VARCHAR(255) NOT NULL,
        ingested_by_name VARCHAR(255) NOT NULL,
        embedding vector({EMBEDDING_DIM}) NOT NULL,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
        PRIMARY KEY (instance_id, id),
        CONSTRAINT agent_memories_taxonomy_check
            CHECK (taxonomy IN ('episodic', 'semantic', 'procedural', 'sensory'))
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS agent_memories_ingested_by_idx
        ON memories.agent_memories (instance_id, ingested_by)
    """,
    """
    CREATE INDEX IF NOT EXISTS agent_memories_embedding_hnsw
        ON memories.agent_memories
        USING hnsw (embedding vector_cosine_ops)
    """,
    "DROP SCHEMA IF EXISTS public CASCADE",
)

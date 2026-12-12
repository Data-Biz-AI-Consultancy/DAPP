"""Add staging/embeddings.agent_memories for HTTP agent ingest.

Revision ID: 0002_agent_memories
Revises: 0001_vector_memory
Create Date: 2026-04-12

"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "0002_agent_memories"
down_revision: Union[str, None] = "0001_vector_memory"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS staging.agent_memories (
            id VARCHAR(255),
            title VARCHAR(1024),
            content TEXT,
            cleaned_content TEXT,
            category VARCHAR(255),
            metadata JSONB,
            content_hash VARCHAR(64) PRIMARY KEY,
            processed INTEGER DEFAULT 0,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS embeddings.agent_memories (
            id VARCHAR(255) PRIMARY KEY DEFAULT gen_random_uuid()::text,
            content TEXT,
            metadata JSONB,
            embedding extensions.vector(768),
            source_id VARCHAR(255) GENERATED ALWAYS AS (metadata->>'id') STORED
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS embeddings.agent_memories")
    op.execute("DROP TABLE IF EXISTS staging.agent_memories")

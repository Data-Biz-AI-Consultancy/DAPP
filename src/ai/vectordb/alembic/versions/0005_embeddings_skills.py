"""Add embeddings.skills for semantic skill package search.

Revision ID: 0005_embeddings_skills
Revises: 0004_agent_memories_ingested_by
Create Date: 2026-04-12

"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "0005_embeddings_skills"
down_revision: Union[str, None] = "0004_agent_memories_ingested_by"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS embeddings.skills (
            name TEXT PRIMARY KEY,
            content TEXT,
            embedding extensions.vector(768),
            metadata JSONB,
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS embeddings.skills")

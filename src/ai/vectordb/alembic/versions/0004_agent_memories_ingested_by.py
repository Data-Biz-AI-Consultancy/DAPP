"""Add required ingested_by / ingested_by_name to staging.agent_memories.

Revision ID: 0004_agent_memories_ingested_by
Revises: 0003_drop_legacy_memory_sources
Create Date: 2026-04-12

"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "0004_agent_memories_ingested_by"
down_revision: Union[str, None] = "0003_drop_legacy_memory_sources"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE staging.agent_memories
            ADD COLUMN IF NOT EXISTS ingested_by VARCHAR(255),
            ADD COLUMN IF NOT EXISTS ingested_by_name VARCHAR(255)
        """
    )
    op.execute(
        """
        UPDATE staging.agent_memories
        SET
            ingested_by = COALESCE(NULLIF(ingested_by, ''), 'unknown'),
            ingested_by_name = COALESCE(NULLIF(ingested_by_name, ''), 'unknown')
        WHERE ingested_by IS NULL OR ingested_by_name IS NULL
           OR ingested_by = '' OR ingested_by_name = ''
        """
    )
    op.execute(
        """
        ALTER TABLE staging.agent_memories
            ALTER COLUMN ingested_by SET NOT NULL,
            ALTER COLUMN ingested_by_name SET NOT NULL
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS staging_agent_memories_ingested_by_idx
            ON staging.agent_memories (ingested_by)
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS staging.staging_agent_memories_ingested_by_idx")
    op.execute(
        """
        ALTER TABLE staging.agent_memories
            DROP COLUMN IF EXISTS ingested_by_name,
            DROP COLUMN IF EXISTS ingested_by
        """
    )

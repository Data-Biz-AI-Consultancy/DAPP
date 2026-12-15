"""Add config.soul durable agent soul / system-prompt store.

Revision ID: 0007_config_soul
Revises: 0006_state_agent_kv
Create Date: 2026-05-15

"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "0007_config_soul"
down_revision: Union[str, None] = "0006_state_agent_kv"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS config")
    op.execute(
        """
        DO $$
        BEGIN
          EXECUTE format(
            'ALTER DATABASE %I SET search_path TO "$user", extensions, '
            'staging, embeddings, fact, episodic, state, config',
            current_database()
          );
        END
        $$
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS config.soul (
            instance_id TEXT NOT NULL,
            payload JSONB NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            PRIMARY KEY (instance_id)
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS config.soul")
    op.execute(
        """
        DO $$
        BEGIN
          EXECUTE format(
            'ALTER DATABASE %I SET search_path TO "$user", extensions, '
            'staging, embeddings, fact, episodic, state',
            current_database()
          );
        END
        $$
        """
    )
    op.execute("DROP SCHEMA IF EXISTS config CASCADE")

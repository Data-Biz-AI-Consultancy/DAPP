"""Add state.agent_kv durable agent working-memory KV store.

Revision ID: 0006_state_agent_kv
Revises: 0005_embeddings_skills
Create Date: 2026-05-12

"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "0006_state_agent_kv"
down_revision: Union[str, None] = "0005_embeddings_skills"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS state")
    # %% → % for psycopg2 (format(%I) must not be treated as bind params).
    op.execute(
        """
        DO $$
        BEGIN
          EXECUTE format(
            'ALTER DATABASE %%I SET search_path TO "$user", extensions, '
            'staging, embeddings, fact, episodic, state',
            current_database()
          );
        END
        $$
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS state.agent_kv (
            namespace TEXT NOT NULL,
            key TEXT NOT NULL,
            value JSONB NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            expires_at TIMESTAMPTZ NULL,
            PRIMARY KEY (namespace, key)
        )
        """
    )
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS state_agent_kv_expires_at_idx
            ON state.agent_kv (expires_at)
            WHERE expires_at IS NOT NULL
        """
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS state.state_agent_kv_expires_at_idx")
    op.execute("DROP TABLE IF EXISTS state.agent_kv")
    op.execute(
        """
        DO $$
        BEGIN
          EXECUTE format(
            'ALTER DATABASE %%I SET search_path TO "$user", extensions, '
            'staging, embeddings, fact, episodic',
            current_database()
          );
        END
        $$
        """
    )
    op.execute("DROP SCHEMA IF EXISTS state CASCADE")

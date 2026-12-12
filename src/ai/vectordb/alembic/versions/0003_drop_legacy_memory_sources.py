"""Drop legacy Notion/Substack/LinkedIn staging and embeddings tables.

Revision ID: 0003_drop_legacy_memory_sources
Revises: 0002_agent_memories
Create Date: 2026-04-12

"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op

revision: str = "0003_drop_legacy_memory_sources"
down_revision: Union[str, None] = "0002_agent_memories"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_LEGACY = ("notion_pages", "substack_posts", "linkedin_posts")


def upgrade() -> None:
    for name in _LEGACY:
        op.execute(f"DROP TABLE IF EXISTS embeddings.{name}")
        op.execute(f"DROP TABLE IF EXISTS staging.{name}")


def downgrade() -> None:
    # Intentionally empty: legacy source tables are not restored.
    pass

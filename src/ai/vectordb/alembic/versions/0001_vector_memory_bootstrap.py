"""Initial VectorDB memory schema (mirrors src/ai/vectordb/init bootstrap SQL).

Revision ID: 0001_vector_memory
Revises:
Create Date: 2025-10-31

"""

from __future__ import annotations

from pathlib import Path
from typing import Sequence, Union

from alembic import op
from sqlalchemy import text

revision: str = "0001_vector_memory"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_INIT_DIR = Path(__file__).resolve().parents[2] / "init" / "memory"
_INIT_SCRIPTS = (
    "01_extensions_and_schemas.sql",
    "02_memory_tables.sql",
    "03_state_tables.sql",
    "04_config_tables.sql",
)


def _exec_sql(connection, sql: str) -> None:
    """Run raw SQL via text() so format(%I) is not treated as psycopg2 binds."""
    connection.execute(text(sql))


def _run_init_sql() -> None:
    connection = op.get_bind()
    for name in _INIT_SCRIPTS:
        sql = (_INIT_DIR / name).read_text(encoding="utf-8")
        if name == "01_extensions_and_schemas.sql":
            # Docker init may drop public; Alembic stores alembic_version there by
            # default, so keep public when applying the same SQL via migrations.
            sql = sql.replace("DROP SCHEMA IF EXISTS public CASCADE;", "")
        _exec_sql(connection, sql)
        if name == "01_extensions_and_schemas.sql":
            # Docker init runs each file in a new session; mirror search_path for 02_*.
            _exec_sql(
                connection,
                'SET search_path TO "$user", extensions, staging, '
                "embeddings, fact, episodic, state, config",
            )


def upgrade() -> None:
    _run_init_sql()


def downgrade() -> None:
    op.execute("DROP SCHEMA IF EXISTS staging CASCADE")
    op.execute("DROP SCHEMA IF EXISTS embeddings CASCADE")
    op.execute("DROP SCHEMA IF EXISTS fact CASCADE")
    op.execute("DROP SCHEMA IF EXISTS episodic CASCADE")
    op.execute("DROP SCHEMA IF EXISTS extensions CASCADE")
    op.execute("CREATE SCHEMA IF NOT EXISTS public")

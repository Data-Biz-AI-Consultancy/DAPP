"""Execute guarded reads and the fixed m_* table listing."""

from __future__ import annotations

import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import text

from src.ai.memory.errors import redact
from src.mcp.sql_guard import STATEMENT_TIMEOUT, SqlGuardError, clamp_row_limit, guarded_sql
from src.utils.db_clients import get_vector_db_engine

logger = logging.getLogger("dapp.mcp.sql")

_LIST_TABLES_SQL = """
SELECT n.nspname AS schema_name, c.relname AS table_name
FROM pg_catalog.pg_class AS c
JOIN pg_catalog.pg_namespace AS n ON n.oid = c.relnamespace
WHERE n.nspname IN ('m_staging', 'm_embeddings', 'm_fact', 'm_episodic')
  AND c.relkind = 'r'
ORDER BY n.nspname, c.relname
"""


def execute_guarded_sql(sql: str, limit: int | None = 100) -> dict:
    """Run one validated SELECT inside a read-only transaction."""
    cap = clamp_row_limit(100 if limit is None else limit)
    bounded = guarded_sql(sql, cap)
    try:
        columns, rows = _run_readonly(bounded, cap)
    except SqlGuardError:
        raise
    except Exception as exc:
        logger.warning("guarded SQL failed: %s", type(exc).__name__)
        message = redact(exc)[:300] or "VectorDB query failed"
        raise SqlGuardError(message) from exc
    return {
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "limit": cap,
    }


def list_memory_tables() -> dict:
    """List base tables in the memory schemas. The SQL is fixed, not caller SQL."""
    try:
        columns, rows = _run_readonly(_LIST_TABLES_SQL, 100)
    except Exception as exc:
        logger.warning("list tables failed: %s", type(exc).__name__)
        raise SqlGuardError(redact(exc)[:300] or "VectorDB query failed") from exc
    return {"columns": columns, "rows": rows, "row_count": len(rows)}


def _run_readonly(sql: str, limit: int) -> tuple[list[str], list[dict]]:
    engine = get_vector_db_engine()
    try:
        with engine.connect() as conn:
            transaction = conn.begin()
            try:
                conn.execute(text("SET TRANSACTION READ ONLY"))
                conn.execute(text(f"SET LOCAL statement_timeout = '{STATEMENT_TIMEOUT}'"))
                result = conn.execute(text(sql))
                columns = list(result.keys())
                rows: list[dict] = []
                for mapping in result.mappings():
                    rows.append(jsonable(dict(mapping)))
                    if len(rows) >= limit:
                        break
                transaction.rollback()
                return columns, rows
            except Exception:
                transaction.rollback()
                raise
    finally:
        engine.dispose()


def jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)

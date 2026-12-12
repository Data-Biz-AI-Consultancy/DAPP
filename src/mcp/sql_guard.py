"""Read-only SQL guard for VectorDB agent queries.

One SELECT (or WITH … SELECT) against the memory schemas. The rendered
statement is what gets executed, so comments cannot escape the row cap.
"""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

from src.ai.memory.errors import redact

ALLOWED_SCHEMAS = frozenset(
    {"m_staging", "m_embeddings", "m_fact", "m_episodic"}
)
MAX_ROWS = 100
STATEMENT_TIMEOUT = "5s"

_BANNED_FUNCTIONS = frozenset(
    {
        "pg_read_file",
        "pg_read_binary_file",
        "pg_ls_dir",
        "pg_stat_file",
        "lo_import",
        "lo_export",
        "lo_from_bytea",
        "dblink",
        "dblink_exec",
        "dblink_connect",
        "pg_terminate_backend",
        "pg_cancel_backend",
        "set_config",
        "pg_reload_conf",
        "pg_rotate_logfile",
        "pg_advisory_lock",
        "pg_sleep",
        "pg_read_server_files",
    }
)

_FORBIDDEN_TYPE_NAMES = (
    "Insert",
    "Update",
    "Delete",
    "Drop",
    "Create",
    "Alter",
    "Command",
    "Merge",
    "TruncateTable",
    "Analyze",
    "Grant",
    "Revoke",
    "Set",
    "Copy",
    "Transaction",
    "Commit",
    "Rollback",
    "Describe",
    "Use",
    "Pragma",
    "Lock",
    "Show",
    "Into",
)

_QUERY_TYPE_NAMES = ("Select", "Union", "Intersect", "Except")


class SqlRejected(ValueError):
    """The statement is not a single allowlisted read."""


SqlGuardError = SqlRejected


def clamp_row_limit(limit: int | None) -> int:
    try:
        value = int(limit)  # type: ignore[arg-type]
    except (TypeError, ValueError) as exc:
        raise SqlRejected("limit must be an integer") from exc
    if value < 1:
        raise SqlRejected("limit must be >= 1")
    return min(value, MAX_ROWS)


def guard_sql(sql: str) -> str:
    """Validate one read-only statement and return it without a trailing semicolon."""
    _assert_read_only(_parse_one(sql))
    cleaned = sql.strip()
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].rstrip()
    return cleaned


def guarded_sql(sql: str, limit: int | None = MAX_ROWS) -> str:
    """Validate ``sql`` and return it wrapped in a hard row cap."""
    cap = clamp_row_limit(MAX_ROWS if limit is None else limit)
    statement = _parse_one(sql)
    _assert_read_only(statement)
    rendered = statement.sql(dialect="postgres")
    if ";" in rendered:
        raise SqlRejected("Exactly one SQL statement is allowed")
    return f"SELECT * FROM ({rendered}) AS _dapp_guard LIMIT {cap}"


def _parse_one(sql: str) -> exp.Expression:
    raw = (sql or "").strip()
    if not raw:
        raise SqlRejected("SQL is empty")
    if "\x00" in raw:
        raise SqlRejected("SQL contains a null byte")
    try:
        statements = sqlglot.parse(raw, read="postgres")
    except ParseError as exc:
        raise SqlRejected(f"SQL parse failed: {redact(exc)}") from exc
    statements = [item for item in statements if item is not None]
    if len(statements) != 1:
        raise SqlRejected("Exactly one SQL statement is allowed")
    return statements[0]


def _assert_read_only(statement: exp.Expression) -> None:
    query_types = _types(_QUERY_TYPE_NAMES)
    if not isinstance(statement, query_types):
        raise SqlRejected("Only SELECT or WITH … SELECT is allowed")
    forbidden = _types(_FORBIDDEN_TYPE_NAMES)
    cte_names = _cte_names(statement)
    for node in statement.walk():
        if isinstance(node, forbidden):
            raise SqlRejected(f"Forbidden SQL construct: {type(node).__name__}")
        if isinstance(node, exp.Select) and node.args.get("into"):
            raise SqlRejected("SELECT INTO is not allowed")
        if isinstance(node, exp.Select) and node.args.get("locks"):
            raise SqlRejected("Row locks are not allowed")
        _reject_banned_function(node)
        if isinstance(node, exp.Table):
            _check_table(node, cte_names)


def _cte_names(statement: exp.Expression) -> set[str]:
    names: set[str] = set()
    cte_type = getattr(exp, "CTE", None)
    if cte_type is None:
        return names
    for cte in statement.find_all(cte_type):
        alias = getattr(cte, "alias", None)
        if alias is None:
            continue
        name = alias if isinstance(alias, str) else getattr(alias, "name", "")
        if name:
            names.add(str(name).lower())
    return names


def _check_table(table: exp.Table, cte_names: set[str]) -> None:
    name = (table.name or "").lower()
    schema = (table.db or "")
    schema_name = schema.lower() if isinstance(schema, str) else str(schema).lower()
    catalog = table.catalog or ""
    if catalog:
        raise SqlRejected("Database-qualified names are not allowed")
    if not schema_name:
        if name in cte_names:
            return
        raise SqlRejected(
            f"Unqualified table {name or '(unknown)'} is not allowed; "
            "schema-qualify an m_* table"
        )
    if schema_name not in ALLOWED_SCHEMAS:
        raise SqlRejected(f"Schema {schema_name} is not allowed")


def _reject_banned_function(node: exp.Expression) -> None:
    name = _function_name(node)
    if name and name in _BANNED_FUNCTIONS:
        raise SqlRejected(f"Forbidden function: {name}")


def _function_name(node: exp.Expression) -> str:
    if not isinstance(node, (exp.Anonymous, exp.Func)):
        return ""
    raw = getattr(node, "name", None)
    if isinstance(raw, str) and raw:
        return raw.lower()
    this = node.args.get("this")
    if isinstance(this, str):
        return this.lower()
    if isinstance(this, exp.Identifier):
        return this.name.lower()
    return ""


def _types(names: tuple[str, ...]) -> tuple[type, ...]:
    found = tuple(getattr(exp, name) for name in names if hasattr(exp, name))
    if not found:
        return (exp.Expression,)
    return found

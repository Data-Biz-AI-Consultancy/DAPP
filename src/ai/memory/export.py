"""Streaming VectorDB memory export (facts / events / staging / embeddings)."""

from __future__ import annotations

import csv
import io
import json
import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Iterator, Mapping, Sequence

from sqlalchemy import text

from src.ai.memory.errors import (
    ExportFormatError,
    MemoryStoreError,
    UnknownExportTableError,
    redact,
)
from src.utils.db_clients import get_vector_db_engine

logger = logging.getLogger("dapp.memory.export")

# Alias → (qualified table, SELECT list, csv allowed).
# Identifiers are never taken from caller input; SQL is built only from this map.
_EXPORT_TABLES: dict[str, tuple[str, str, bool]] = {
    "facts": (
        "fact.memory_facts",
        "id, entity_name, entity_type, fact_details, source_table, source_id, "
        "confidence, created_at, updated_at",
        True,
    ),
    "events": (
        "episodic.memory_events",
        "id, event_name, event_description, event_timestamp, actors, "
        "source_table, source_id, outcome, created_at",
        True,
    ),
    "staging": (
        "staging.agent_memories",
        "id, title, content, cleaned_content, category, metadata, "
        "ingested_by, ingested_by_name, content_hash, processed, created_at",
        False,
    ),
    "embeddings": (
        "embeddings.agent_memories",
        "id, content, metadata, embedding::text AS embedding, source_id",
        False,
    ),
}

DEFAULT_EXPORT_TABLES: tuple[str, ...] = tuple(_EXPORT_TABLES.keys())
EXPORT_FORMATS = frozenset({"jsonl", "csv"})
_YIELD_PER = 500


def normalize_export_tables(tables: Sequence[str] | None) -> list[str]:
    """Return a de-duplicated allowlisted export alias list (default: all four)."""
    if tables is None:
        return list(DEFAULT_EXPORT_TABLES)
    chosen = [str(name).strip() for name in tables if str(name).strip()]
    if not chosen:
        return list(DEFAULT_EXPORT_TABLES)
    unknown = [name for name in chosen if name not in _EXPORT_TABLES]
    if unknown:
        allowed = ", ".join(DEFAULT_EXPORT_TABLES)
        raise UnknownExportTableError(
            f"Unknown export table(s): {', '.join(unknown)}. Allowed: {allowed}"
        )
    seen: set[str] = set()
    ordered: list[str] = []
    for name in chosen:
        if name not in seen:
            seen.add(name)
            ordered.append(name)
    return ordered


def parse_tables_param(raw: str | None) -> list[str]:
    """Parse ``tables=facts,events,...`` into normalized aliases."""
    if raw is None or not str(raw).strip():
        return list(DEFAULT_EXPORT_TABLES)
    parts = [part.strip() for part in str(raw).split(",")]
    return normalize_export_tables(parts)


def normalize_export_format(fmt: str | None) -> str:
    chosen = (fmt or "jsonl").strip().lower() or "jsonl"
    if chosen not in EXPORT_FORMATS:
        raise ExportFormatError(
            f"Unsupported export format: {fmt!r}. Allowed: jsonl, csv"
        )
    return chosen


def validate_export_request(
    tables: Sequence[str] | None,
    fmt: str | None,
) -> tuple[list[str], str]:
    """Validate tables + format. CSV is only allowed for facts/events."""
    chosen = normalize_export_tables(tables)
    export_format = normalize_export_format(fmt)
    if export_format == "csv":
        blocked = [name for name in chosen if not _EXPORT_TABLES[name][2]]
        if blocked:
            raise ExportFormatError(
                "format=csv only supports facts and events; "
                f"got {', '.join(blocked)}. Use format=jsonl for staging/embeddings."
            )
    return chosen, export_format


def iter_memory_export(
    tables: Sequence[str] | None = None,
    fmt: str | None = "jsonl",
) -> Iterator[str]:
    """Yield NDJSON or CSV chunks for the selected memory tables.

    JSONL (preferred, multi-table): one object per line::

        {"table":"facts","row":{...}}

    Embeddings vectors are float arrays inside ``row.embedding``.

    CSV (facts/events only): section markers then header + rows::

        # table=facts
        id,entity_name,...
        1,...
    """
    chosen, export_format = validate_export_request(tables, fmt)
    engine = get_vector_db_engine()
    try:
        with engine.connect().execution_options(stream_results=True) as conn:
            if export_format == "jsonl":
                yield from _iter_jsonl(conn, chosen)
            else:
                yield from _iter_csv(conn, chosen)
    except (UnknownExportTableError, ExportFormatError):
        raise
    except Exception as exc:
        logger.warning("memory export failed: %s", redact(exc))
        raise MemoryStoreError("Memory export failed") from exc
    finally:
        engine.dispose()


def _iter_jsonl(conn, tables: Sequence[str]) -> Iterator[str]:
    for alias in tables:
        for row in _stream_rows(conn, alias):
            payload = {"table": alias, "row": _serialize_row(alias, row)}
            yield json.dumps(payload, default=_json_default, separators=(",", ":")) + "\n"


def _iter_csv(conn, tables: Sequence[str]) -> Iterator[str]:
    for alias in tables:
        yield f"# table={alias}\n"
        columns: list[str] | None = None
        for row in _stream_rows(conn, alias):
            serialized = _serialize_row(alias, row)
            if columns is None:
                columns = list(serialized.keys())
                yield _csv_line(columns) + "\n"
            yield _csv_line([_csv_cell(serialized.get(col)) for col in columns]) + "\n"
        if columns is None:
            # Empty table: still emit a stable header from the SELECT list.
            columns = _header_columns(alias)
            yield _csv_line(columns) + "\n"


def _stream_rows(conn, alias: str) -> Iterator[Mapping[str, Any]]:
    qualified, select_list, _csv_ok = _EXPORT_TABLES[alias]
    statement = text(f"SELECT {select_list} FROM {qualified}")
    result = conn.execution_options(yield_per=_YIELD_PER).execute(statement)
    for mapping in result.mappings():
        yield mapping


def _serialize_row(alias: str, row: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in dict(row).items():
        if alias == "embeddings" and key == "embedding":
            out[key] = _vector_to_floats(value)
        else:
            out[key] = _serialize_value(value)
    return out


def _serialize_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", errors="replace")
    if isinstance(value, memoryview):
        return bytes(value).decode("utf-8", errors="replace")
    if isinstance(value, dict):
        return {str(k): _serialize_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serialize_value(item) for item in value]
    return value


def _vector_to_floats(value: Any) -> list[float] | None:
    """Serialize a pgvector value as a JSON float array."""
    if value is None:
        return None
    if isinstance(value, (list, tuple)):
        return [float(x) for x in value]
    text_value = str(value).strip()
    if not text_value or text_value.lower() == "null":
        return None
    if text_value.startswith("[") and text_value.endswith("]"):
        text_value = text_value[1:-1].strip()
    if not text_value:
        return []
    return [float(part.strip()) for part in text_value.split(",") if part.strip()]


def _json_default(value: Any) -> Any:
    serialized = _serialize_value(value)
    if serialized is value and not isinstance(value, (str, int, float, bool, type(None))):
        return str(value)
    return serialized


def _header_columns(alias: str) -> list[str]:
    _qualified, select_list, _csv_ok = _EXPORT_TABLES[alias]
    columns: list[str] = []
    for part in select_list.split(","):
        token = part.strip()
        if " AS " in token.upper():
            columns.append(token.rsplit(None, 1)[-1])
        else:
            columns.append(token.split(".")[-1])
    return columns


def _csv_line(values: Sequence[Any]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="")
    writer.writerow(list(values))
    return buf.getvalue()


def _csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, default=_json_default, separators=(",", ":"))
    return str(value)

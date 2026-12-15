"""Streaming lake memory export (facts / events / staging / embeddings)."""

from __future__ import annotations

import csv
import io
import json
import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Iterator, Sequence

from src.ai.memory.errors import (
    ExportFormatError,
    MemoryStoreError,
    UnknownExportTableError,
)
from src.ai.memory.lake_store import get_memory_store
from src.lake.errors import LakeNotConfiguredError

logger = logging.getLogger("dapp.memory.export")

# Alias → csv allowed.
_EXPORT_TABLES: dict[str, bool] = {
    "facts": True,
    "events": True,
    "staging": False,
    "embeddings": False,
}

DEFAULT_EXPORT_TABLES: tuple[str, ...] = tuple(_EXPORT_TABLES.keys())
EXPORT_FORMATS = frozenset({"jsonl", "csv"})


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
        blocked = [name for name in chosen if not _EXPORT_TABLES[name]]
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

        {"table":"<alias>","row":{...}}
    """
    chosen, export_format = validate_export_request(tables, fmt)
    store = get_memory_store()
    try:
        if export_format == "csv":
            yield from _iter_csv(store, chosen)
        else:
            yield from _iter_jsonl(store, chosen)
    except (MemoryStoreError, LakeNotConfiguredError, ExportFormatError, UnknownExportTableError):
        raise
    except Exception as exc:
        logger.warning("memory export failed: %s", type(exc).__name__)
        raise MemoryStoreError("Memory export failed") from exc


def _iter_jsonl(store, tables: list[str]) -> Iterator[str]:
    for alias in tables:
        for row in store.iter_export(alias):
            payload = {"table": alias, "row": _json_safe(row)}
            yield json.dumps(payload, ensure_ascii=False, default=_json_default) + "\n"


def _iter_csv(store, tables: list[str]) -> Iterator[str]:
    for alias in tables:
        rows = list(store.iter_export(alias))
        if not rows:
            continue
        fieldnames: list[str] = []
        seen: set[str] = set()
        for row in rows:
            for key in row.keys():
                if key not in seen:
                    seen.add(key)
                    fieldnames.append(key)
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        yield buf.getvalue()
        buf.seek(0)
        buf.truncate(0)
        for row in rows:
            safe = {k: _csv_cell(row.get(k)) for k in fieldnames}
            writer.writerow(safe)
            yield buf.getvalue()
            buf.seek(0)
            buf.truncate(0)


def _json_safe(row: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in row.items():
        out[key] = _json_default(value) if isinstance(value, (datetime, date)) else value
    return out


def _json_default(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _csv_cell(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, default=_json_default)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value

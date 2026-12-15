"""MotherDuck → private lake offload (warehouse compute → object lake).

Phase 1 lands Parquet/JSONL under ``raw/olap-offload/{ts}/``.
This is **not** Hermes park-upload and **not** ops-Postgres reverse ETL.
Legacy Postgres reverse ETL remains in ``reverse_etl.py`` (manual/CLI only).
"""

from __future__ import annotations

import io
import json
import logging
import os
import re
import time
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Callable, Optional, Sequence

logger = logging.getLogger("dapp.olap.offload")

# Default marts previously pushed via reverse ETL — short names resolve under t_jager.
DEFAULT_OFFLOAD_TABLES: tuple[str, ...] = (
    "t_jager.fct_linkedin_personal_account_post_engagement",
    "t_jager.fct_linkedin_company_page_post_engagement",
    "t_jager.timeslot_recommendations",
    "t_jager.public_holidays",
    "t_jager.sum_content_marketing_daily_performance",
    "t_jager.cdp_companies",
    "t_jager.cdp_persons",
    "t_jager.cdp_activities",
    "t_jager.cdp_leads",
    "t_jager.sum_cdp_weekly_network_digest",
)

_TABLE_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)?$")
_DEFAULT_SCHEMA = "t_jager"
_ALLOWED_FORMATS = frozenset({"parquet", "jsonl"})


class OffloadError(RuntimeError):
    """Base offload failure."""


class OffloadNotConfiguredError(OffloadError):
    """Lake or MotherDuck credentials missing — callers map lake miss to HTTP 503."""


class OffloadValidationError(OffloadError):
    """Bad table name or format."""


def normalize_table_ref(raw: str) -> str:
    """Return ``schema.table``; bare names default to ``t_jager``."""
    name = (raw or "").strip()
    if not name or not _TABLE_RE.match(name):
        raise OffloadValidationError(
            f"Invalid table ref {raw!r}; expected schema.table or table "
            f"(letters, digits, underscore)"
        )
    if "." not in name:
        return f"{_DEFAULT_SCHEMA}.{name}"
    return name


def normalize_tables(tables: Sequence[str] | None) -> list[str]:
    """De-dupe preserve order; empty/None → default t_jager mart set."""
    if not tables:
        return list(DEFAULT_OFFLOAD_TABLES)
    seen: set[str] = set()
    out: list[str] = []
    for item in tables:
        ref = normalize_table_ref(item)
        if ref not in seen:
            seen.add(ref)
            out.append(ref)
    return out


def normalize_format(fmt: str | None) -> str:
    value = (fmt or "parquet").strip().lower()
    if value not in _ALLOWED_FORMATS:
        raise OffloadValidationError(
            f"Unsupported format {fmt!r}. Allowed: parquet, jsonl"
        )
    return value


def _json_default(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", errors="replace")
    return str(value)


def rows_to_jsonl(rows: Sequence[dict[str, Any]]) -> bytes:
    lines = [
        json.dumps(row, default=_json_default, ensure_ascii=False) for row in rows
    ]
    body = "\n".join(lines)
    if body:
        body += "\n"
    return body.encode("utf-8")


def rows_to_parquet(rows: Sequence[dict[str, Any]]) -> bytes:
    import pyarrow as pa
    import pyarrow.parquet as pq

    if not rows:
        table = pa.table({})
    else:
        # Normalize non-JSON-native values for Arrow.
        cleaned = [
            {k: _arrow_value(v) for k, v in row.items()} for row in rows
        ]
        table = pa.Table.from_pylist(cleaned)
    buf = io.BytesIO()
    pq.write_table(table, buf)
    return buf.getvalue()


def _arrow_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", errors="replace")
    return value


def _object_basename(table_ref: str, fmt: str) -> str:
    safe = table_ref.replace(".", "__")
    return f"{safe}.{fmt}"


def connect_motherduck(
    *,
    token: str | None = None,
    database: str | None = None,
):
    """Open a DuckDB MotherDuck connection (caller closes)."""
    import duckdb

    md_token = (token if token is not None else os.getenv("MOTHERDUCK_TOKEN") or "").strip()
    md_db = (
        database
        if database is not None
        else (os.getenv("MOTHERDUCK_DATABASE") or "staging")
    ).strip() or "staging"
    if not md_token:
        raise OffloadNotConfiguredError(
            "MOTHERDUCK_TOKEN is required for MotherDuck offload"
        )
    return duckdb.connect(f"md:{md_db}?token={md_token}")


def fetch_table_rows(conn: Any, table_ref: str) -> list[dict[str, Any]]:
    """SELECT * from a fully-qualified MotherDuck table."""
    # Identifiers already validated by normalize_table_ref.
    schema, table = table_ref.split(".", 1)
    sql = f'SELECT * FROM "{schema}"."{table}"'
    logger.info("offload fetch table=%s", table_ref)
    result = conn.execute(sql)
    cols = [desc[0] for desc in result.description]
    return [dict(zip(cols, row)) for row in result.fetchall()]


def run_offload(
    *,
    tables: Sequence[str] | None = None,
    fmt: str | None = "parquet",
    conn: Any = None,
    put_bytes: Optional[Callable[..., str]] = None,
    lake_configured: Optional[Callable[[], bool]] = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    """Read MotherDuck tables and write artifacts under ``raw/olap-offload/{ts}/``.

    Returns a dict suitable for the HTTP ``OffloadResponse`` body.
    """
    from src.utils import lake_s3

    start = time.time()
    chosen = normalize_tables(tables)
    format_name = normalize_format(fmt)

    configured = lake_configured or lake_s3.lake_configured
    if not configured():
        raise OffloadNotConfiguredError(
            "Private lake is not configured "
            "(set LAKE_S3_ENDPOINT, LAKE_S3_ACCESS_KEY, "
            "LAKE_S3_SECRET_KEY, LAKE_S3_BUCKET)"
        )

    put = put_bytes or lake_s3.put_bytes
    ts = timestamp or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    prefix = lake_s3.raw_prefix("olap-offload", ts)
    own_conn = conn is None
    md_conn = conn
    objects: list[dict[str, Any]] = []

    try:
        if md_conn is None:
            md_conn = connect_motherduck()
        for table_ref in chosen:
            rows = fetch_table_rows(md_conn, table_ref)
            if format_name == "jsonl":
                body = rows_to_jsonl(rows)
                content_type = "application/x-ndjson"
            else:
                body = rows_to_parquet(rows)
                content_type = "application/vnd.apache.parquet"
            key = f"{prefix}{_object_basename(table_ref, format_name)}"
            put(
                key,
                body,
                content_type=content_type,
                metadata={
                    "source": "motherduck-offload",
                    "table": table_ref,
                    "format": format_name,
                },
            )
            objects.append(
                {
                    "table": table_ref,
                    "key": key,
                    "rows": len(rows),
                    "bytes": len(body),
                    "format": format_name,
                }
            )

        manifest = {
            "kind": "olap-offload",
            "timestamp": ts,
            "prefix": prefix,
            "format": format_name,
            "tables": [o["table"] for o in objects],
            "objects": objects,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        manifest_key = f"{prefix}manifest.json"
        put(
            manifest_key,
            json.dumps(manifest, indent=2, sort_keys=True).encode("utf-8"),
            content_type="application/json",
            metadata={"source": "motherduck-offload", "kind": "manifest"},
        )
    finally:
        if own_conn and md_conn is not None:
            try:
                md_conn.close()
            except Exception:  # noqa: BLE001
                pass

    duration = round(time.time() - start, 2)
    logger.info(
        "offload complete prefix=%s tables=%s duration=%.2fs",
        prefix,
        len(objects),
        duration,
    )
    return {
        "status": "success",
        "pipeline": "offload",
        "duration_seconds": duration,
        "prefix": prefix,
        "format": format_name,
        "objects": objects,
        "manifest_key": f"{prefix}manifest.json",
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    result = run_offload()
    print(json.dumps(result, indent=2))

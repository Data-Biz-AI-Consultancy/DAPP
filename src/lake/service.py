"""Thin private-lake operations over ``src.utils.lake_s3``."""

from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timezone
from typing import Any, Literal, Optional

from src.lake.errors import (
    LakeNotConfiguredError,
    LakeObjectMissingError,
    LakeQueryUnavailableError,
    LakeValidationError,
)
from src.utils import lake_s3

logger = logging.getLogger(__name__)

# External park-only uploads. Client ``kind=dapp`` is rejected — clone via
# per-plane AI exports (``/memory/export``, ``/state/export``, skills download,
# ``/config/soul``) instead of a bundled snapshot.
BackupKind = Literal["hermes", "vectordb"]

_INSTANCE_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}$")
_KEY_SEGMENT_RE = re.compile(r"^[a-zA-Z0-9._@+-]+$")
_BACKUP_TS_RE = re.compile(r"^\d{8}T\d{6}Z$")
_DEFAULT_ARCHIVE_NAME = "opt-data.tar.zst"
_MANIFEST_NAME = "manifest.json"
_MAX_ARCHIVE_BYTES = 512 * 1024 * 1024
_MAX_OBJECT_BYTES = 64 * 1024 * 1024


def _require_s3() -> None:
    if not lake_s3.lake_configured():
        raise LakeNotConfiguredError(
            "Private lake S3 is not configured "
            "(set LAKE_S3_ENDPOINT, LAKE_S3_ACCESS_KEY, LAKE_S3_SECRET_KEY, LAKE_S3_BUCKET)"
        )


def _validate_instance_id(instance_id: str) -> str:
    value = (instance_id or "").strip()
    if not value or not _INSTANCE_RE.match(value):
        raise LakeValidationError(
            "instance_id must be 1–64 chars: alphanumeric, dot, underscore, hyphen"
        )
    return value


def _validate_kind(kind: str) -> BackupKind:
    normalized = (kind or "hermes").strip().lower()
    if normalized == "dapp":
        raise LakeValidationError(
            "kind=dapp is not accepted on POST /backup; "
            "clone via per-plane AI exports "
            "(/memory/export, /state/export, /skills/download, /config/soul)"
        )
    if normalized not in {"hermes", "vectordb"}:
        raise LakeValidationError("kind must be 'hermes' or 'vectordb'")
    return normalized  # type: ignore[return-value]


def _zone_for_kind(backup_kind: BackupKind) -> str:
    # hermes → backups/; vectordb → memories/ (external park-only dumps)
    if backup_kind == "hermes":
        return "backups"
    return "memories"


def _normalize_raw_key(key: str) -> str:
    value = (key or "").strip().lstrip("/")
    if not value:
        raise LakeValidationError("key is required")
    if value.startswith("raw/"):
        value = value[len("raw/") :]
    parts = value.split("/")
    if any(p in {"", ".", ".."} for p in parts):
        raise LakeValidationError("key must be a relative path without '..' segments")
    for part in parts:
        if not _KEY_SEGMENT_RE.match(part):
            raise LakeValidationError(f"invalid key segment: {part!r}")
    if len(value) > 512:
        raise LakeValidationError("key too long (max 512)")
    return value


def _backup_ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def upload_backup(
    *,
    instance_id: str,
    archive: bytes,
    kind: str = "hermes",
    archive_filename: Optional[str] = None,
    manifest: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Store archive + manifest under ``hermes/{instance_id}/backups|memories/{ts}/``."""
    _require_s3()
    instance = _validate_instance_id(instance_id)
    backup_kind = _validate_kind(kind)
    if not archive:
        raise LakeValidationError("archive body is required")
    if len(archive) > _MAX_ARCHIVE_BYTES:
        raise LakeValidationError(
            f"archive exceeds {_MAX_ARCHIVE_BYTES} byte Phase-0 size cap"
        )

    name = (archive_filename or _DEFAULT_ARCHIVE_NAME).strip() or _DEFAULT_ARCHIVE_NAME
    if "/" in name or name in {".", ".."} or not _KEY_SEGMENT_RE.match(name):
        raise LakeValidationError("archive_filename must be a single safe path segment")

    ts = _backup_ts()
    # hermes → backups/{ts}/; vectordb → memories/{ts}/
    zone = _zone_for_kind(backup_kind)
    prefix = lake_s3.hermes_prefix(instance, zone, ts)
    archive_key = f"{prefix}{name}"
    manifest_key = f"{prefix}{_MANIFEST_NAME}"

    payload: dict[str, Any] = {
        "instance_id": instance,
        "kind": backup_kind,
        "timestamp": ts,
        "prefix": prefix,
        "archive_key": archive_key,
        "archive_filename": name,
        "archive_bytes": len(archive),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    if manifest:
        if not isinstance(manifest, dict):
            raise LakeValidationError("manifest must be a JSON object")
        payload["manifest"] = manifest

    try:
        lake_s3.put_bytes(
            archive_key,
            archive,
            content_type="application/octet-stream",
            metadata={"instance_id": instance, "kind": backup_kind},
        )
        lake_s3.put_bytes(
            manifest_key,
            json.dumps(payload, indent=2, sort_keys=True).encode("utf-8"),
            content_type="application/json",
        )
    except lake_s3.LakeNotConfiguredError as exc:
        raise LakeNotConfiguredError(str(exc)) from exc
    except ValueError as exc:
        raise LakeValidationError(str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.warning("backup upload failed: %s", type(exc).__name__)
        raise LakeNotConfiguredError(
            f"Failed to store backup: {type(exc).__name__}"
        ) from exc

    return {
        "status": "stored",
        "instance_id": instance,
        "kind": backup_kind,
        "timestamp": ts,
        "prefix": prefix,
        "archive_key": archive_key,
        "manifest_key": manifest_key,
        "bytes": len(archive),
    }


def _listed_objects(listed: Any) -> list[Any]:
    """Normalize list_keys return (dict page or bare list) to an object iterable."""
    if isinstance(listed, dict):
        return list(listed.get("objects") or [])
    if isinstance(listed, list):
        return listed
    return []


def _obj_key(obj: Any) -> str:
    key = getattr(obj, "key", None)
    if key:
        return str(key)
    if isinstance(obj, dict):
        return str(obj.get("key") or "")
    return ""


def _obj_size(obj: Any) -> Optional[int]:
    size = getattr(obj, "size", None)
    if size is None and isinstance(obj, dict):
        size = obj.get("size")
    return int(size) if size is not None else None


def list_backups(
    *,
    instance_id: Optional[str] = None,
    kind: Optional[str] = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """List Hermes backups and/or legacy park dumps under ``hermes/``."""
    _require_s3()
    max_items = max(1, min(int(limit), 500))
    filter_kind: Optional[BackupKind] = _validate_kind(kind) if kind else None
    if instance_id:
        instance = _validate_instance_id(instance_id)
        if filter_kind == "vectordb":
            prefix = lake_s3.hermes_prefix(instance, "memories")
        elif filter_kind == "hermes":
            prefix = lake_s3.hermes_prefix(instance, "backups")
        else:
            prefix = lake_s3.hermes_prefix(instance)
    else:
        prefix = lake_s3.PREFIX_HERMES

    try:
        listed = lake_s3.list_keys(prefix, max_keys=1000)
    except lake_s3.LakeNotConfiguredError as exc:
        raise LakeNotConfiguredError(str(exc)) from exc
    except ValueError as exc:
        raise LakeValidationError(str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.warning("backup list failed: %s", type(exc).__name__)
        raise LakeNotConfiguredError(
            f"Failed to list backups: {type(exc).__name__}"
        ) from exc

    grouped: dict[str, dict[str, Any]] = {}
    for obj in _listed_objects(listed):
        key = _obj_key(obj)
        if not key:
            continue
        parts = key.split("/")
        if len(parts) < 5 or parts[0] != "hermes":
            continue
        inst = parts[1]
        zone = parts[2]
        inferred: Optional[BackupKind] = None
        ts: Optional[str] = None
        entry_prefix: Optional[str] = None
        if zone == "backups" and len(parts) >= 5:
            if parts[3] == "vectordb":
                inferred = "vectordb"
                ts = parts[4] if len(parts) > 4 else None
                entry_prefix = (
                    f"hermes/{inst}/backups/vectordb/{ts}/" if ts else None
                )
            else:
                inferred = "hermes"
                ts = parts[3]
                entry_prefix = f"hermes/{inst}/backups/{ts}/"
                if ts and not _BACKUP_TS_RE.match(ts):
                    continue
        elif zone == "memories" and len(parts) >= 5:
            # Live memories JSON live under memories/{staging|facts|…}/ —
            # only timestamped dump folders count as vectordb park uploads.
            candidate_ts = parts[3]
            if not _BACKUP_TS_RE.match(candidate_ts):
                continue
            inferred = "vectordb"
            ts = candidate_ts
            entry_prefix = f"hermes/{inst}/memories/{ts}/"
        else:
            continue
        if not ts or not entry_prefix:
            continue
        if filter_kind and inferred != filter_kind:
            continue
        bucket_key = f"{inst}/{inferred}/{ts}"
        entry = grouped.setdefault(
            bucket_key,
            {
                "instance_id": inst,
                "kind": inferred,
                "timestamp": ts,
                "prefix": entry_prefix,
                "objects": [],
                "bytes": 0,
            },
        )
        entry["objects"].append(key)
        size = _obj_size(obj)
        if size:
            entry["bytes"] += size

    items = sorted(
        grouped.values(),
        key=lambda item: item["timestamp"],
        reverse=True,
    )
    return items[:max_items]


def put_raw_object(
    *,
    key: str,
    body: bytes,
    content_type: Optional[str] = None,
) -> dict[str, Any]:
    """Put an object under ``raw/{key}``."""
    _require_s3()
    relative = _normalize_raw_key(key)
    if body is None:
        raise LakeValidationError("body is required")
    if len(body) > _MAX_OBJECT_BYTES:
        raise LakeValidationError(
            f"object exceeds {_MAX_OBJECT_BYTES} byte Phase-0 size cap"
        )
    full_key = f"{lake_s3.raw_prefix()}{relative}"
    ctype = content_type or "application/octet-stream"
    try:
        lake_s3.put_bytes(full_key, body, content_type=ctype)
    except lake_s3.LakeNotConfiguredError as exc:
        raise LakeNotConfiguredError(str(exc)) from exc
    except ValueError as exc:
        raise LakeValidationError(str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.warning("object put failed: %s", type(exc).__name__)
        raise LakeNotConfiguredError(
            f"Failed to put lake object: {type(exc).__name__}"
        ) from exc
    return {
        "status": "stored",
        "key": relative,
        "s3_key": full_key,
        "bytes": len(body),
        "etag": None,
        "content_type": ctype,
    }


def list_raw_objects(
    *,
    prefix: str = "",
    limit: int = 100,
) -> list[dict[str, Any]]:
    """List landing-zone objects under ``raw/`` (+ optional sub-prefix)."""
    _require_s3()
    relative = (prefix or "").strip().lstrip("/")
    if relative.startswith("raw/"):
        relative = relative[len("raw/") :]
    if relative:
        trimmed = relative.rstrip("/")
        if trimmed:
            _normalize_raw_key(trimmed)
        list_prefix = f"{lake_s3.raw_prefix()}{relative}"
    else:
        list_prefix = lake_s3.raw_prefix()

    try:
        listed = lake_s3.list_keys(
            list_prefix, max_keys=max(1, min(int(limit), 1000))
        )
    except lake_s3.LakeNotConfiguredError as exc:
        raise LakeNotConfiguredError(str(exc)) from exc
    except ValueError as exc:
        raise LakeValidationError(str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.warning("object list failed: %s", type(exc).__name__)
        raise LakeNotConfiguredError(
            f"Failed to list lake objects: {type(exc).__name__}"
        ) from exc

    raw_root = lake_s3.PREFIX_RAW
    items: list[dict[str, Any]] = []
    for obj in _listed_objects(listed):
        key = _obj_key(obj)
        if not key or not key.startswith(raw_root):
            continue
        etag = getattr(obj, "etag", None)
        if etag is None and isinstance(obj, dict):
            etag = obj.get("etag")
        if isinstance(etag, str):
            etag = etag.strip('"')
        size = getattr(obj, "size", None)
        if size is None and isinstance(obj, dict):
            size = obj.get("size")
        last_modified = getattr(obj, "last_modified", None)
        if last_modified is None and isinstance(obj, dict):
            last_modified = obj.get("last_modified")
        items.append(
            {
                "key": key[len(raw_root) :],
                "s3_key": key,
                "bytes": size,
                "etag": etag,
                "last_modified": last_modified,
            }
        )
    return items[: max(1, min(int(limit), 1000))]


def get_raw_object(key: str) -> tuple[bytes, dict[str, Any]]:
    """Download a landing-zone object by relative key."""
    _require_s3()
    relative = _normalize_raw_key(key)
    full_key = f"{lake_s3.raw_prefix()}{relative}"
    try:
        body, meta = lake_s3.get_bytes(full_key)
    except lake_s3.LakeObjectNotFoundError as exc:
        raise LakeObjectMissingError(f"Lake object not found: {relative}") from exc
    except lake_s3.LakeNotConfiguredError as exc:
        raise LakeNotConfiguredError(str(exc)) from exc
    except ValueError as exc:
        raise LakeValidationError(str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.warning("object get failed: %s", type(exc).__name__)
        raise LakeNotConfiguredError(
            f"Failed to get lake object: {type(exc).__name__}"
        ) from exc

    if hasattr(meta, "size"):
        size = meta.size
        content_type = meta.content_type
        last_modified = meta.last_modified
        etag = meta.etag
    elif isinstance(meta, dict):
        size = meta.get("content_length", meta.get("size"))
        content_type = meta.get("content_type")
        last_modified = meta.get("last_modified")
        etag = meta.get("etag")
    else:
        size, content_type, last_modified, etag = len(body), None, None, None

    return body, {
        "key": relative,
        "s3_key": full_key,
        "bytes": size if size is not None else len(body),
        "etag": etag,
        "content_type": content_type or "application/octet-stream",
        "last_modified": last_modified,
    }


def lake_health() -> dict[str, Any]:
    """Lightweight lake status (auth still applied by the router)."""
    s3_ok = lake_s3.lake_configured()
    lakekeeper = bool(lake_s3.lakekeeper_url())
    bucket = None
    endpoint_set = bool((os.getenv("LAKE_S3_ENDPOINT") or "").strip())
    if s3_ok:
        try:
            bucket = lake_s3.get_bucket_name()
        except lake_s3.LakeNotConfiguredError:
            s3_ok = False
    return {
        "status": "ok" if s3_ok else "not_configured",
        "s3_configured": s3_ok,
        "bucket": bucket,
        "endpoint_set": endpoint_set,
        "lakekeeper_configured": lakekeeper,
        "query_available": s3_ok,
    }


def _duck_endpoint(endpoint: str) -> str:
    value = endpoint.strip()
    for prefix in ("https://", "http://"):
        if value.startswith(prefix):
            value = value[len(prefix) :]
            break
    return value.rstrip("/")


def _sql_escape(value: str) -> str:
    return value.replace("'", "''")


def _json_safe_rows(rows: list[list[Any]]) -> list[list[Any]]:
    out: list[list[Any]] = []
    for row in rows:
        safe: list[Any] = []
        for cell in row:
            if isinstance(cell, (bytes, bytearray)):
                import base64

                safe.append(base64.b64encode(bytes(cell)).decode("ascii"))
            elif isinstance(cell, datetime):
                safe.append(cell.isoformat())
            else:
                try:
                    json.dumps(cell)
                    safe.append(cell)
                except TypeError:
                    safe.append(str(cell))
        out.append(safe)
    return out


def run_lake_query(sql: str, *, max_rows: int = 500) -> dict[str, Any]:
    """Run read-only SQL via DuckDB against lake S3 (Iceberg optional)."""
    statement = (sql or "").strip().rstrip(";")
    if not statement:
        raise LakeValidationError("sql is required")
    if len(statement) > 20_000:
        raise LakeValidationError("sql exceeds 20KB limit")
    if ";" in statement:
        raise LakeValidationError("Multiple statements are not allowed")

    lower = statement.lower()
    if not (lower.startswith("select") or lower.startswith("with")):
        raise LakeValidationError("Only SELECT / WITH queries are allowed on /lake/query")
    forbidden = (
        "attach ",
        "copy ",
        "create ",
        "delete ",
        "drop ",
        "insert ",
        "update ",
        "alter ",
        "pragma ",
        "install ",
        "load ",
        "export ",
        "import ",
        "call ",
    )
    for token in forbidden:
        if token in lower:
            raise LakeValidationError(
                f"Disallowed SQL keyword near {token.strip()!r}"
            )

    _require_s3()
    limit = max(1, min(int(max_rows), 5000))

    try:
        import duckdb
    except ImportError as exc:
        raise LakeQueryUnavailableError(
            "duckdb is required for /lake/query but is not available"
        ) from exc

    settings = lake_s3.get_lake_settings()
    con = duckdb.connect(database=":memory:")
    try:
        try:
            con.execute("INSTALL httpfs; LOAD httpfs;")
        except Exception as exc:  # noqa: BLE001
            raise LakeQueryUnavailableError(
                f"DuckDB httpfs unavailable ({type(exc).__name__})"
            ) from exc
        try:
            con.execute("INSTALL iceberg; LOAD iceberg;")
        except Exception:
            logger.info("DuckDB iceberg extension unavailable; S3/parquet still works")

        con.execute(f"SET s3_endpoint='{_duck_endpoint(settings.endpoint)}';")
        con.execute(f"SET s3_access_key_id='{_sql_escape(settings.access_key)}';")
        con.execute(f"SET s3_secret_access_key='{_sql_escape(settings.secret_key)}';")
        con.execute(f"SET s3_region='{_sql_escape(settings.region)}';")
        con.execute(
            f"SET s3_url_style='{'path' if settings.path_style else 'vhost'}';"
        )
        con.execute(
            "SET s3_use_ssl="
            + ("true" if settings.endpoint.startswith("https") else "false")
        )

        limited_sql = f"SELECT * FROM ({statement}) AS _q LIMIT {limit + 1}"
        try:
            relation = con.execute(limited_sql)
        except Exception as exc:  # noqa: BLE001
            msg = str(exc)
            for secret in (settings.access_key, settings.secret_key):
                if secret and secret in msg:
                    msg = msg.replace(secret, "***")
            raise LakeValidationError(f"Query failed: {msg}") from exc

        columns = [d[0] for d in relation.description]
        fetched = relation.fetchall()
        truncated = len(fetched) > limit
        rows = _json_safe_rows([list(row) for row in fetched[:limit]])
        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "truncated": truncated,
            "engine": "duckdb",
            "lakekeeper": lake_s3.lakekeeper_url(),
        }
    finally:
        con.close()

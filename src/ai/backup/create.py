"""Assemble a DAPP export archive and upload it to the private lake."""

from __future__ import annotations

import hashlib
import io
import json
import logging
import zipfile
from datetime import date, datetime, timezone
from typing import Any

from src.ai.backup.errors import (
    BackupNotConfiguredError,
    BackupStoreError,
    BackupValidationError,
)
from src.ai.config.errors import ConfigNotFoundError, ConfigStoreError
from src.ai.config.factory import get_soul_store
from src.ai.config.validation import validate_instance_id
from src.ai.memory.errors import MemoryStoreError
from src.ai.memory.export import DEFAULT_EXPORT_TABLES, iter_memory_export
from src.ai.skills.errors import SkillsStoreError
from src.ai.skills.factory import get_skills_store
from src.ai.state.errors import StateStoreError
from src.ai.state.factory import get_agent_kv_store
from src.lake.errors import LakeNotConfiguredError, LakeValidationError
from src.lake.service import upload_backup

logger = logging.getLogger("dapp.backup")

# Match lake Phase-0 archive cap (512 MiB).
MAX_ARCHIVE_BYTES = 512 * 1024 * 1024
_ARCHIVE_FILENAME = "dapp-backup.zip"
_MEMORY_TABLES = tuple(DEFAULT_EXPORT_TABLES)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _json_default(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _soul_bytes(instance_id: str) -> bytes:
    try:
        entry = get_soul_store().get(instance_id)
    except ConfigNotFoundError:
        entry = {
            "instance_id": instance_id,
            "payload": None,
            "updated_at": None,
        }
    except ConfigStoreError as exc:
        raise BackupStoreError("Soul export failed") from exc
    return json.dumps(entry, default=_json_default, indent=2, sort_keys=True).encode(
        "utf-8"
    )


def _memory_table_bytes() -> dict[str, bytes]:
    """Collect per-table JSONL dumps keyed by alias (facts, events, …)."""
    out: dict[str, bytes] = {}
    try:
        for alias in _MEMORY_TABLES:
            chunks = list(iter_memory_export(tables=[alias], fmt="jsonl"))
            out[alias] = "".join(chunks).encode("utf-8")
    except MemoryStoreError as exc:
        raise BackupStoreError("Memory export failed") from exc
    return out


def _state_kv_bytes() -> bytes:
    try:
        items = get_agent_kv_store().export_all()
    except StateStoreError as exc:
        raise BackupStoreError("State export failed") from exc
    lines: list[str] = []
    for item in items:
        lines.append(
            json.dumps(item, ensure_ascii=False, default=_json_default, separators=(",", ":"))
        )
    body = "\n".join(lines)
    if body:
        body += "\n"
    return body.encode("utf-8")


def _skills_zip_bytes() -> bytes:
    try:
        return get_skills_store().zip_all_bytes()
    except SkillsStoreError as exc:
        raise BackupStoreError("Skills zip failed") from exc


def assemble_backup_archive(
    *,
    instance_id: str | None = None,
) -> tuple[bytes, dict[str, Any]]:
    """Build ``dapp-backup.zip`` + client-facing checksum/manifest payload.

    Archive layout::

        soul.json
        memory/{facts,events,staging,embeddings}.jsonl
        state/kv.jsonl
        skills.zip
        manifest.json
    """
    iid = validate_instance_id(instance_id)
    created_at = _utcnow()

    soul = _soul_bytes(iid)
    memory_files = _memory_table_bytes()
    state_kv = _state_kv_bytes()
    skills_zip = _skills_zip_bytes()

    checksums: dict[str, str] = {
        f"memory/{alias}.jsonl": _sha256_hex(data)
        for alias, data in memory_files.items()
    }
    checksums["skills.zip"] = _sha256_hex(skills_zip)

    manifest: dict[str, Any] = {
        "kind": "dapp",
        "instance_id": iid,
        "created_at": created_at.isoformat(),
        "checksums": checksums,
        "contents": [
            "soul.json",
            *[f"memory/{alias}.jsonl" for alias in _MEMORY_TABLES],
            "state/kv.jsonl",
            "skills.zip",
            "manifest.json",
        ],
    }
    manifest_bytes = json.dumps(
        manifest, indent=2, sort_keys=True, default=_json_default
    ).encode("utf-8")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("soul.json", soul)
        for alias, data in memory_files.items():
            zf.writestr(f"memory/{alias}.jsonl", data)
        zf.writestr("state/kv.jsonl", state_kv)
        zf.writestr("skills.zip", skills_zip)
        zf.writestr("manifest.json", manifest_bytes)

    archive = buf.getvalue()
    if len(archive) > MAX_ARCHIVE_BYTES:
        raise BackupValidationError(
            f"backup archive exceeds {MAX_ARCHIVE_BYTES} byte size cap "
            f"(got {len(archive)} bytes)"
        )
    return archive, manifest


def create_backup(*, instance_id: str | None = None) -> dict[str, Any]:
    """Assemble the export archive and upload it with ``kind=dapp``.

    Lands at ``hermes/{instance_id}/backups/{ts}/`` via ``upload_backup``.
    """
    iid = validate_instance_id(instance_id)
    try:
        archive, manifest = assemble_backup_archive(instance_id=iid)
    except BackupValidationError:
        raise
    except BackupStoreError:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.warning("backup assemble failed: %s", type(exc).__name__)
        raise BackupStoreError("Backup assembly failed") from exc

    try:
        result = upload_backup(
            instance_id=iid,
            archive=archive,
            kind="dapp",
            archive_filename=_ARCHIVE_FILENAME,
            manifest=manifest,
        )
    except LakeNotConfiguredError as exc:
        raise BackupNotConfiguredError(str(exc)) from exc
    except LakeValidationError as exc:
        # Size / filename validation from the lake layer → 400.
        raise BackupValidationError(str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.warning("backup upload failed: %s", type(exc).__name__)
        raise BackupStoreError("Backup upload failed") from exc

    return {
        "status": "stored",
        "instance_id": result["instance_id"],
        "kind": result["kind"],
        "timestamp": result["timestamp"],
        "prefix": result["prefix"],
        "archive_key": result["archive_key"],
        "manifest_key": result["manifest_key"],
        "bytes": result["bytes"],
        "checksums": manifest["checksums"],
    }

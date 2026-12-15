"""Durable agent soul store — Postgres ``config.soul`` + in-memory tests."""

from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timezone
from typing import Any, Protocol

from sqlalchemy import text

from src.ai.config.errors import (
    ConfigNotFoundError,
    ConfigStoreError,
    ConfigValidationError,
)
from src.ai.config.validation import validate_instance_id, validate_soul_payload
from src.utils.db_clients import get_vector_db_engine

logger = logging.getLogger("dapp.config.soul")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _json_param(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _row_to_dict(row: Any) -> dict[str, Any]:
    return {
        "instance_id": row["instance_id"],
        "payload": row["payload"],
        "updated_at": row["updated_at"],
    }


class SoulStore(Protocol):
    def get(self, instance_id: str | None = None) -> dict[str, Any]: ...

    def put(
        self, payload: dict[str, Any], instance_id: str | None = None
    ) -> dict[str, Any]: ...


class PostgresSoulStore:
    """Postgres-backed store on the memories VectorDB (DATABASE_URL)."""

    def get(self, instance_id: str | None = None) -> dict[str, Any]:
        iid = validate_instance_id(instance_id)
        engine = get_vector_db_engine()
        try:
            with engine.connect() as conn:
                row = (
                    conn.execute(
                        text(
                            """
                            SELECT instance_id, payload, updated_at
                            FROM config.soul
                            WHERE instance_id = :instance_id
                            """
                        ),
                        {"instance_id": iid},
                    )
                    .mappings()
                    .first()
                )
            if row is None:
                raise ConfigNotFoundError(f"soul not found for instance: {iid}")
            return _row_to_dict(row)
        except (ConfigValidationError, ConfigNotFoundError):
            raise
        except Exception as exc:
            logger.warning("soul get failed: %s", type(exc).__name__)
            raise ConfigStoreError("Soul get failed") from exc
        finally:
            engine.dispose()

    def put(
        self, payload: dict[str, Any], instance_id: str | None = None
    ) -> dict[str, Any]:
        iid = validate_instance_id(instance_id)
        body = validate_soul_payload(payload)
        now = _utcnow()
        engine = get_vector_db_engine()
        try:
            with engine.connect() as conn:
                with conn.begin():
                    row = conn.execute(
                        text(
                            """
                            INSERT INTO config.soul
                                (instance_id, payload, updated_at)
                            VALUES
                                (:instance_id, CAST(:payload AS jsonb), :updated_at)
                            ON CONFLICT (instance_id) DO UPDATE SET
                                payload = EXCLUDED.payload,
                                updated_at = EXCLUDED.updated_at
                            RETURNING instance_id, payload, updated_at
                            """
                        ),
                        {
                            "instance_id": iid,
                            "payload": _json_param(body),
                            "updated_at": now,
                        },
                    ).mappings().one()
            return _row_to_dict(row)
        except (ConfigValidationError, ConfigNotFoundError):
            raise
        except Exception as exc:
            logger.warning("soul put failed: %s", type(exc).__name__)
            raise ConfigStoreError("Soul put failed") from exc
        finally:
            engine.dispose()


class InMemorySoulStore:
    """Process-local store for unit / API tests (no Postgres)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._data: dict[str, dict[str, Any]] = {}

    def get(self, instance_id: str | None = None) -> dict[str, Any]:
        iid = validate_instance_id(instance_id)
        with self._lock:
            entry = self._data.get(iid)
            if entry is None:
                raise ConfigNotFoundError(f"soul not found for instance: {iid}")
            return dict(entry)

    def put(
        self, payload: dict[str, Any], instance_id: str | None = None
    ) -> dict[str, Any]:
        iid = validate_instance_id(instance_id)
        body = validate_soul_payload(payload)
        entry = {
            "instance_id": iid,
            "payload": body,
            "updated_at": _utcnow(),
        }
        with self._lock:
            self._data[iid] = entry
        return dict(entry)

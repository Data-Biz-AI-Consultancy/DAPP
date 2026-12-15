"""Durable agent working-memory KV — Postgres ``state.agent_kv`` + in-memory tests."""

from __future__ import annotations

import logging
import threading
from datetime import datetime, timedelta, timezone
from typing import Any, Protocol

from sqlalchemy import text

from src.ai.state.errors import StateNotFoundError, StateStoreError, StateValidationError
from src.ai.state.validation import (
    validate_key,
    validate_namespace,
    validate_ttl_seconds,
    validate_value_size,
)
from src.utils.db_clients import get_vector_db_engine

logger = logging.getLogger("dapp.state.kv")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _is_expired(expires_at: datetime | None, *, now: datetime | None = None) -> bool:
    if expires_at is None:
        return False
    current = now or _utcnow()
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return expires_at <= current


class AgentKvStore(Protocol):
    def put(
        self,
        namespace: str,
        key: str,
        value: Any,
        ttl_seconds: int | None = None,
    ) -> dict[str, Any]: ...

    def get(self, namespace: str, key: str) -> dict[str, Any]: ...

    def delete(self, namespace: str, key: str) -> dict[str, Any]: ...

    def list_keys(
        self, namespace: str, *, include_values: bool = False
    ) -> list[dict[str, Any]]: ...

    def export_all(
        self, namespace: str | None = None
    ) -> list[dict[str, Any]]: ...


class PostgresAgentKvStore:
    """Postgres-backed store on the memories VectorDB (DATABASE_URL)."""

    def put(
        self,
        namespace: str,
        key: str,
        value: Any,
        ttl_seconds: int | None = None,
    ) -> dict[str, Any]:
        ns = validate_namespace(namespace)
        k = validate_key(key)
        validate_value_size(value)
        ttl = validate_ttl_seconds(ttl_seconds)
        now = _utcnow()
        expires_at = (now + timedelta(seconds=ttl)) if ttl is not None else None

        engine = get_vector_db_engine()
        try:
            with engine.connect() as conn:
                with conn.begin():
                    row = conn.execute(
                        text(
                            """
                            INSERT INTO state.agent_kv
                                (namespace, key, value, updated_at, expires_at)
                            VALUES
                                (:namespace, :key, CAST(:value AS jsonb),
                                 :updated_at, :expires_at)
                            ON CONFLICT (namespace, key) DO UPDATE SET
                                value = EXCLUDED.value,
                                updated_at = EXCLUDED.updated_at,
                                expires_at = EXCLUDED.expires_at
                            RETURNING namespace, key, value, updated_at, expires_at
                            """
                        ),
                        {
                            "namespace": ns,
                            "key": k,
                            "value": _json_param(value),
                            "updated_at": now,
                            "expires_at": expires_at,
                        },
                    ).mappings().one()
            return _row_to_dict(row)
        except (StateValidationError, StateNotFoundError):
            raise
        except Exception as exc:
            logger.warning("state put failed: %s", type(exc).__name__)
            raise StateStoreError("State put failed") from exc
        finally:
            engine.dispose()

    def get(self, namespace: str, key: str) -> dict[str, Any]:
        ns = validate_namespace(namespace)
        k = validate_key(key)
        engine = get_vector_db_engine()
        try:
            with engine.connect() as conn:
                with conn.begin():
                    row = (
                        conn.execute(
                            text(
                                """
                                SELECT namespace, key, value, updated_at, expires_at
                                FROM state.agent_kv
                                WHERE namespace = :namespace AND key = :key
                                """
                            ),
                            {"namespace": ns, "key": k},
                        )
                        .mappings()
                        .first()
                    )
                    if row is None:
                        raise StateNotFoundError(
                            f"state key not found: {ns}/{k}"
                        )
                    if _is_expired(row["expires_at"]):
                        conn.execute(
                            text(
                                """
                                DELETE FROM state.agent_kv
                                WHERE namespace = :namespace AND key = :key
                                """
                            ),
                            {"namespace": ns, "key": k},
                        )
                        raise StateNotFoundError(
                            f"state key not found: {ns}/{k}"
                        )
                    return _row_to_dict(row)
        except (StateValidationError, StateNotFoundError):
            raise
        except Exception as exc:
            logger.warning("state get failed: %s", type(exc).__name__)
            raise StateStoreError("State get failed") from exc
        finally:
            engine.dispose()

    def delete(self, namespace: str, key: str) -> dict[str, Any]:
        ns = validate_namespace(namespace)
        k = validate_key(key)
        engine = get_vector_db_engine()
        try:
            with engine.connect() as conn:
                with conn.begin():
                    result = conn.execute(
                        text(
                            """
                            DELETE FROM state.agent_kv
                            WHERE namespace = :namespace AND key = :key
                            """
                        ),
                        {"namespace": ns, "key": k},
                    )
            return {
                "status": "deleted",
                "namespace": ns,
                "key": k,
                "deleted": result.rowcount > 0,
            }
        except StateValidationError:
            raise
        except Exception as exc:
            logger.warning("state delete failed: %s", type(exc).__name__)
            raise StateStoreError("State delete failed") from exc
        finally:
            engine.dispose()

    def list_keys(
        self, namespace: str, *, include_values: bool = False
    ) -> list[dict[str, Any]]:
        ns = validate_namespace(namespace)
        engine = get_vector_db_engine()
        try:
            with engine.connect() as conn:
                with conn.begin():
                    # Lazy-delete expired rows in this namespace on list.
                    conn.execute(
                        text(
                            """
                            DELETE FROM state.agent_kv
                            WHERE namespace = :namespace
                              AND expires_at IS NOT NULL
                              AND expires_at <= NOW()
                            """
                        ),
                        {"namespace": ns},
                    )
                    cols = "namespace, key, updated_at, expires_at"
                    if include_values:
                        cols = "namespace, key, value, updated_at, expires_at"
                    rows = (
                        conn.execute(
                            text(
                                f"""
                                SELECT {cols}
                                FROM state.agent_kv
                                WHERE namespace = :namespace
                                ORDER BY key
                                """
                            ),
                            {"namespace": ns},
                        )
                        .mappings()
                        .all()
                    )
            return [_row_to_dict(row, include_value=include_values) for row in rows]
        except StateValidationError:
            raise
        except Exception as exc:
            logger.warning("state list failed: %s", type(exc).__name__)
            raise StateStoreError("State list failed") from exc
        finally:
            engine.dispose()

    def export_all(
        self, namespace: str | None = None
    ) -> list[dict[str, Any]]:
        ns = validate_namespace(namespace) if namespace is not None else None
        engine = get_vector_db_engine()
        try:
            with engine.connect() as conn:
                with conn.begin():
                    if ns is not None:
                        conn.execute(
                            text(
                                """
                                DELETE FROM state.agent_kv
                                WHERE namespace = :namespace
                                  AND expires_at IS NOT NULL
                                  AND expires_at <= NOW()
                                """
                            ),
                            {"namespace": ns},
                        )
                        rows = (
                            conn.execute(
                                text(
                                    """
                                    SELECT namespace, key, value, updated_at, expires_at
                                    FROM state.agent_kv
                                    WHERE namespace = :namespace
                                    ORDER BY namespace, key
                                    """
                                ),
                                {"namespace": ns},
                            )
                            .mappings()
                            .all()
                        )
                    else:
                        conn.execute(
                            text(
                                """
                                DELETE FROM state.agent_kv
                                WHERE expires_at IS NOT NULL
                                  AND expires_at <= NOW()
                                """
                            )
                        )
                        rows = (
                            conn.execute(
                                text(
                                    """
                                    SELECT namespace, key, value, updated_at, expires_at
                                    FROM state.agent_kv
                                    ORDER BY namespace, key
                                    """
                                )
                            )
                            .mappings()
                            .all()
                        )
            return [_row_to_dict(row) for row in rows]
        except StateValidationError:
            raise
        except Exception as exc:
            logger.warning("state export failed: %s", type(exc).__name__)
            raise StateStoreError("State export failed") from exc
        finally:
            engine.dispose()


class InMemoryAgentKvStore:
    """Process-local store for unit / API tests (no Postgres)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._data: dict[tuple[str, str], dict[str, Any]] = {}

    def put(
        self,
        namespace: str,
        key: str,
        value: Any,
        ttl_seconds: int | None = None,
    ) -> dict[str, Any]:
        ns = validate_namespace(namespace)
        k = validate_key(key)
        validate_value_size(value)
        ttl = validate_ttl_seconds(ttl_seconds)
        now = _utcnow()
        expires_at = (now + timedelta(seconds=ttl)) if ttl is not None else None
        entry = {
            "namespace": ns,
            "key": k,
            "value": value,
            "updated_at": now,
            "expires_at": expires_at,
        }
        with self._lock:
            self._data[(ns, k)] = entry
        return dict(entry)

    def get(self, namespace: str, key: str) -> dict[str, Any]:
        ns = validate_namespace(namespace)
        k = validate_key(key)
        with self._lock:
            entry = self._data.get((ns, k))
            if entry is None:
                raise StateNotFoundError(f"state key not found: {ns}/{k}")
            if _is_expired(entry["expires_at"]):
                del self._data[(ns, k)]
                raise StateNotFoundError(f"state key not found: {ns}/{k}")
            return dict(entry)

    def delete(self, namespace: str, key: str) -> dict[str, Any]:
        ns = validate_namespace(namespace)
        k = validate_key(key)
        with self._lock:
            deleted = self._data.pop((ns, k), None) is not None
        return {
            "status": "deleted",
            "namespace": ns,
            "key": k,
            "deleted": deleted,
        }

    def list_keys(
        self, namespace: str, *, include_values: bool = False
    ) -> list[dict[str, Any]]:
        ns = validate_namespace(namespace)
        now = _utcnow()
        with self._lock:
            expired = [
                pair
                for pair, entry in self._data.items()
                if pair[0] == ns and _is_expired(entry["expires_at"], now=now)
            ]
            for pair in expired:
                del self._data[pair]
            items = [
                entry
                for pair, entry in self._data.items()
                if pair[0] == ns
            ]
        items.sort(key=lambda e: e["key"])
        result: list[dict[str, Any]] = []
        for entry in items:
            item = {
                "namespace": entry["namespace"],
                "key": entry["key"],
                "updated_at": entry["updated_at"],
                "expires_at": entry["expires_at"],
            }
            if include_values:
                item["value"] = entry["value"]
            result.append(item)
        return result

    def export_all(
        self, namespace: str | None = None
    ) -> list[dict[str, Any]]:
        ns = validate_namespace(namespace) if namespace is not None else None
        now = _utcnow()
        with self._lock:
            if ns is not None:
                expired = [
                    pair
                    for pair, entry in self._data.items()
                    if pair[0] == ns and _is_expired(entry["expires_at"], now=now)
                ]
            else:
                expired = [
                    pair
                    for pair, entry in self._data.items()
                    if _is_expired(entry["expires_at"], now=now)
                ]
            for pair in expired:
                del self._data[pair]
            if ns is not None:
                items = [
                    entry
                    for pair, entry in self._data.items()
                    if pair[0] == ns
                ]
            else:
                items = list(self._data.values())
        items.sort(key=lambda e: (e["namespace"], e["key"]))
        return [
            {
                "namespace": entry["namespace"],
                "key": entry["key"],
                "value": entry["value"],
                "updated_at": entry["updated_at"],
                "expires_at": entry["expires_at"],
            }
            for entry in items
        ]


def _json_param(value: Any) -> str:
    import json

    return json.dumps(value, ensure_ascii=False)


def _row_to_dict(row: Any, *, include_value: bool = True) -> dict[str, Any]:
    data = {
        "namespace": row["namespace"],
        "key": row["key"],
        "updated_at": row["updated_at"],
        "expires_at": row["expires_at"],
    }
    if include_value and "value" in row.keys():
        data["value"] = row["value"]
    return data

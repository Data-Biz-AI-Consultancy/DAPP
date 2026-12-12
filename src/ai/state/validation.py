"""Namespace / key / value validation for durable agent KV."""

from __future__ import annotations

import json
import re
from typing import Any

from src.ai.state.errors import StateValidationError

# Lowercase slug: segments of [a-z0-9] joined by single hyphens.
_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

MAX_NAMESPACE_LEN = 64
MAX_KEY_LEN = 128
MAX_VALUE_BYTES = 256 * 1024  # ~256 KiB
MAX_TTL_SECONDS = 60 * 60 * 24 * 365  # 1 year


def validate_slug(name: str, *, field: str, max_len: int) -> str:
    """Return a validated lowercase slug or raise StateValidationError."""
    if not isinstance(name, str) or not name:
        raise StateValidationError(f"{field} must be a non-empty lowercase slug")
    if len(name) > max_len:
        raise StateValidationError(
            f"{field} must be at most {max_len} characters"
        )
    if not _SLUG_RE.fullmatch(name):
        raise StateValidationError(
            f"{field} must be a lowercase slug "
            "(a-z, 0-9, single hyphens between segments)"
        )
    return name


def validate_namespace(namespace: str) -> str:
    return validate_slug(namespace, field="namespace", max_len=MAX_NAMESPACE_LEN)


def validate_key(key: str) -> str:
    return validate_slug(key, field="key", max_len=MAX_KEY_LEN)


def validate_value_size(value: Any) -> Any:
    """Reject values whose compact JSON encoding exceeds MAX_VALUE_BYTES."""
    try:
        encoded = json.dumps(value, separators=(",", ":"), ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise StateValidationError("value must be JSON-serializable") from exc
    size = len(encoded.encode("utf-8"))
    if size > MAX_VALUE_BYTES:
        raise StateValidationError(
            f"value exceeds {MAX_VALUE_BYTES} bytes "
            f"(got {size} bytes)"
        )
    return value


def validate_ttl_seconds(ttl_seconds: int | None) -> int | None:
    if ttl_seconds is None:
        return None
    if not isinstance(ttl_seconds, int) or isinstance(ttl_seconds, bool):
        raise StateValidationError("ttl_seconds must be an integer")
    if ttl_seconds <= 0:
        raise StateValidationError("ttl_seconds must be a positive integer")
    if ttl_seconds > MAX_TTL_SECONDS:
        raise StateValidationError(
            f"ttl_seconds must be at most {MAX_TTL_SECONDS}"
        )
    return ttl_seconds

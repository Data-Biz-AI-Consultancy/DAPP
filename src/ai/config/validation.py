"""Instance id + soul payload validation for durable config.soul."""

from __future__ import annotations

import json
import os
from typing import Any

from src.ai.config.errors import ConfigValidationError
from src.utils.lake_s3 import DEFAULT_HERMES_INSTANCE_ID

MAX_INSTANCE_ID_LEN = 128
MAX_PAYLOAD_BYTES = 256 * 1024  # ~256 KiB
_OPTIONAL_DICT_KEYS = ("persona", "routing", "metadata")


def default_instance_id() -> str:
    """``HERMES_INSTANCE_ID`` or ``default``."""
    raw = (os.getenv("HERMES_INSTANCE_ID") or DEFAULT_HERMES_INSTANCE_ID).strip().strip(
        "/"
    )
    return raw or DEFAULT_HERMES_INSTANCE_ID


def validate_instance_id(instance_id: str | None) -> str:
    """Return a validated instance id (env default when None/empty)."""
    if instance_id is None or (isinstance(instance_id, str) and not instance_id.strip()):
        return default_instance_id()
    if not isinstance(instance_id, str):
        raise ConfigValidationError("instance_id must be a string")
    cleaned = instance_id.strip().strip("/")
    if not cleaned:
        raise ConfigValidationError("instance_id must be a non-empty string")
    if len(cleaned) > MAX_INSTANCE_ID_LEN:
        raise ConfigValidationError(
            f"instance_id must be at most {MAX_INSTANCE_ID_LEN} characters"
        )
    if any(ch.isspace() for ch in cleaned):
        raise ConfigValidationError("instance_id must not contain whitespace")
    return cleaned


def validate_soul_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize a soul payload; enforce ~256 KiB JSON size."""
    if not isinstance(payload, dict):
        raise ConfigValidationError("soul payload must be an object")

    system_prompt = payload.get("system_prompt")
    if not isinstance(system_prompt, str):
        raise ConfigValidationError("system_prompt is required and must be a string")
    if not system_prompt.strip():
        raise ConfigValidationError("system_prompt must be a non-empty string")

    normalized: dict[str, Any] = {"system_prompt": system_prompt}

    for key in _OPTIONAL_DICT_KEYS:
        if key not in payload or payload[key] is None:
            continue
        value = payload[key]
        if not isinstance(value, dict):
            raise ConfigValidationError(f"{key} must be an object when provided")
        normalized[key] = value

    unknown = set(payload.keys()) - {"system_prompt", *_OPTIONAL_DICT_KEYS}
    if unknown:
        raise ConfigValidationError(
            "unknown soul fields: " + ", ".join(sorted(unknown))
        )

    try:
        encoded = json.dumps(normalized, separators=(",", ":"), ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise ConfigValidationError("soul payload must be JSON-serializable") from exc
    size = len(encoded.encode("utf-8"))
    if size > MAX_PAYLOAD_BYTES:
        raise ConfigValidationError(
            f"soul payload exceeds {MAX_PAYLOAD_BYTES} bytes "
            f"(got {size} bytes)"
        )
    return normalized

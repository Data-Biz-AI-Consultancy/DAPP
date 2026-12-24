"""Ontology key, instance, mapping, and concept-tag validation."""

from __future__ import annotations

import re
from typing import Any

from src.ai.config.validation import validate_instance_id
from src.ai.ontology.errors import OntologyValidationError

ONTOLOGY_KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")
MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_DESCRIPTION_LEN = 1024
MAX_TABLE_LEN = 255
MAX_CONCEPT_LEN = 255
MAX_OWNER_LEN = 255
MAX_CONCEPTS_PER_MEMORY = 20
MAX_CONCEPT_TAG_LEN = 255


def validate_ontology_instance_id(instance_id: str | None) -> str:
    try:
        return validate_instance_id(instance_id)
    except Exception as exc:
        raise OntologyValidationError(str(exc)) from exc


def validate_ontology_key(ontology_key: str | None) -> str:
    if ontology_key is None or not str(ontology_key).strip():
        raise OntologyValidationError("ontology_key is required")
    key = str(ontology_key).strip()
    if not ONTOLOGY_KEY_RE.match(key):
        raise OntologyValidationError(
            "ontology_key must match ^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$"
        )
    if key.endswith(".meta") or key == "mappings":
        raise OntologyValidationError("ontology_key is reserved")
    return key


def validate_description(description: str | None) -> str | None:
    if description is None:
        return None
    text = str(description).strip()
    if not text:
        return None
    if text.startswith(("[", "{")):
        raise OntologyValidationError("description must be a plain string")
    if len(text) > MAX_DESCRIPTION_LEN:
        raise OntologyValidationError(
            f"description must be at most {MAX_DESCRIPTION_LEN} characters"
        )
    return text


def validate_upload_bytes(body: bytes) -> bytes:
    if not body:
        raise OntologyValidationError("ontology_file is empty")
    if len(body) > MAX_UPLOAD_BYTES:
        raise OntologyValidationError(
            f"ontology_file exceeds {MAX_UPLOAD_BYTES} bytes"
        )
    return body


def validate_mapping_payload(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise OntologyValidationError("mapping payload must be an object")
    table = str(payload.get("table") or "").strip()
    concept = str(payload.get("concept") or "").strip()
    if not table:
        raise OntologyValidationError("table is required")
    if not concept:
        raise OntologyValidationError("concept is required")
    if len(table) > MAX_TABLE_LEN:
        raise OntologyValidationError(
            f"table must be at most {MAX_TABLE_LEN} characters"
        )
    if len(concept) > MAX_CONCEPT_LEN:
        raise OntologyValidationError(
            f"concept must be at most {MAX_CONCEPT_LEN} characters"
        )
    owner_raw = payload.get("owner")
    owner = None
    if owner_raw is not None and str(owner_raw).strip():
        owner = str(owner_raw).strip()
        if len(owner) > MAX_OWNER_LEN:
            raise OntologyValidationError(
                f"owner must be at most {MAX_OWNER_LEN} characters"
            )
    authoritative = bool(payload.get("authoritative") or False)
    return {
        "table": table,
        "concept": concept,
        "owner": owner,
        "authoritative": authoritative,
    }


def normalize_ontology_concepts(value: Any) -> list[str]:
    """Return a de-duplicated concept tag list for a memory row."""
    if value is None:
        return []
    if isinstance(value, str):
        items = [value]
    elif isinstance(value, (list, tuple)):
        items = list(value)
    else:
        raise OntologyValidationError("ontology_concepts must be a list of strings")
    out: list[str] = []
    seen: set[str] = set()
    for raw in items:
        text = str(raw).strip()
        if not text:
            continue
        if len(text) > MAX_CONCEPT_TAG_LEN:
            raise OntologyValidationError(
                f"ontology concept must be at most {MAX_CONCEPT_TAG_LEN} characters"
            )
        key = text.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(text)
        if len(out) > MAX_CONCEPTS_PER_MEMORY:
            raise OntologyValidationError(
                f"at most {MAX_CONCEPTS_PER_MEMORY} ontology_concepts per memory"
            )
    return out

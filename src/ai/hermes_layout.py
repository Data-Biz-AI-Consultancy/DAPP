"""Hermes lake object layout helpers under ``hermes/{instance}/…``.

Target layout::

    hermes/{instance}/
      config/soul.json
      state/{namespace}/{key}.json
      skills/{name}/…
      ontology/{key}.*       # RDF vocab + {key}.meta.json + mappings.json
      backups/{ts}/          # external park-only uploads (kind=hermes|vectordb)
      memories/{ts}/…        # legacy park kind=vectordb only; live memories are pgvector
"""

from __future__ import annotations

import os
import re

from src.utils.lake_s3 import DEFAULT_HERMES_INSTANCE_ID, get_hermes_instance_id

# Live planes + park-only backup uploads.
HERMES_SUBTREE_KINDS = frozenset(
    {"config", "state", "memories", "skills", "ontology", "backups"}
)

_SAFE_SEGMENT = re.compile(r"^[a-zA-Z0-9._@+-]+$")


def resolve_instance_id(instance_id: str | None = None) -> str:
    """Return a Hermes instance id (env default when omitted)."""
    if instance_id is None or not str(instance_id).strip():
        return get_hermes_instance_id()
    value = str(instance_id).strip().strip("/")
    return value or DEFAULT_HERMES_INSTANCE_ID


def _join(*parts: str) -> str:
    cleaned = [p.strip("/").strip() for p in parts if p and str(p).strip("/").strip()]
    return "/".join(cleaned)


def hermes_root(instance_id: str | None = None) -> str:
    """``hermes/{instance}/``."""
    return _join("hermes", resolve_instance_id(instance_id)) + "/"


def hermes_key(instance_id: str | None, *parts: str) -> str:
    """Bucket-relative object key under the Hermes instance (no trailing slash)."""
    root = hermes_root(instance_id).rstrip("/")
    tail = _join(*parts)
    if not tail:
        return root
    return f"{root}/{tail}"


def soul_key(instance_id: str | None = None) -> str:
    return hermes_key(instance_id, "config", "soul.json")


def state_key(namespace: str, key: str, instance_id: str | None = None) -> str:
    return hermes_key(instance_id, "state", namespace, f"{key}.json")


def state_prefix(namespace: str | None = None, instance_id: str | None = None) -> str:
    if namespace:
        return hermes_key(instance_id, "state", namespace) + "/"
    return hermes_key(instance_id, "state") + "/"


def memories_prefix(table: str, instance_id: str | None = None) -> str:
    """``hermes/{id}/memories/{table}/`` for facts|events|staging|embeddings…"""
    return hermes_key(instance_id, "memories", table) + "/"


def staging_key(content_hash: str, instance_id: str | None = None) -> str:
    return hermes_key(instance_id, "memories", "staging", f"{content_hash}.json")


def embedding_key(
    source: str, row_id: str, instance_id: str | None = None
) -> str:
    return hermes_key(
        instance_id, "memories", "embeddings", source, f"{row_id}.json"
    )


def embeddings_prefix(source: str | None = None, instance_id: str | None = None) -> str:
    if source:
        return hermes_key(instance_id, "memories", "embeddings", source) + "/"
    return hermes_key(instance_id, "memories", "embeddings") + "/"


def fact_key(fact_id: str, instance_id: str | None = None) -> str:
    return hermes_key(instance_id, "memories", "facts", f"{fact_id}.json")


def event_key(event_id: str, instance_id: str | None = None) -> str:
    return hermes_key(instance_id, "memories", "events", f"{event_id}.json")


def skill_embedding_key(name: str, instance_id: str | None = None) -> str:
    return hermes_key(instance_id, "skills", "_embeddings", f"{name}.json")


def skill_embeddings_prefix(instance_id: str | None = None) -> str:
    return hermes_key(instance_id, "skills", "_embeddings") + "/"


def ontology_prefix(instance_id: str | None = None) -> str:
    """``hermes/{id}/ontology/``."""
    return hermes_key(instance_id, "ontology") + "/"


def ontology_file_key(
    ontology_key: str, extension: str, instance_id: str | None = None
) -> str:
    ext = str(extension or "").lstrip(".")
    return hermes_key(instance_id, "ontology", f"{ontology_key}.{ext}")


def ontology_meta_key(ontology_key: str, instance_id: str | None = None) -> str:
    return hermes_key(instance_id, "ontology", f"{ontology_key}.meta.json")


def ontology_mappings_key(instance_id: str | None = None) -> str:
    return hermes_key(instance_id, "ontology", "mappings.json")


def assert_safe_segment(value: str, *, label: str = "segment") -> str:
    text = (value or "").strip()
    if not text or not _SAFE_SEGMENT.match(text):
        raise ValueError(f"invalid {label}: {value!r}")
    return text


def memory_backend() -> str:
    """``MEMORY_BACKEND``: ``postgres`` (default) or ``memory`` (tests)."""
    raw = (os.getenv("MEMORY_BACKEND") or "postgres").strip().lower() or "postgres"
    if raw in {"postgres", "pg", "pgvector", "db"}:
        return "postgres"
    if raw == "memory":
        return "memory"
    raise RuntimeError(
        "MEMORY_BACKEND must be 'postgres' or 'memory', "
        f"got {raw!r}"
    )

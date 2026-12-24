"""Ontology store factory — lake by default; in-memory for tests."""

from __future__ import annotations

import os
from functools import lru_cache

from src.ai.ontology.store import InMemoryOntologyStore, LakeOntologyStore, OntologyStore


@lru_cache(maxsize=1)
def get_ontology_store() -> OntologyStore:
    """Return the configured OntologyStore.

    ``ONTOLOGY_BACKEND=memory`` selects the in-memory store (tests).
    Default is lake via ``hermes/{instance}/ontology/``.
    """
    backend = os.getenv("ONTOLOGY_BACKEND", "lake").strip().lower() or "lake"
    if backend == "memory":
        return InMemoryOntologyStore()
    if backend in ("lake", "s3"):
        return LakeOntologyStore()
    raise RuntimeError(
        f"Unknown ONTOLOGY_BACKEND '{backend}' (expected 'lake' or 'memory')"
    )


def clear_ontology_store_cache() -> None:
    """Drop the cached store (tests that change ONTOLOGY_BACKEND)."""
    get_ontology_store.cache_clear()

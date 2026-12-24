"""Errors for the ontology store and HTTP surface."""

from __future__ import annotations


class OntologyError(Exception):
    """Base class for ontology failures."""


class OntologyValidationError(OntologyError):
    """Invalid key, file, mapping, or RDF payload (maps to HTTP 400)."""


class OntologyNotFoundError(OntologyError):
    """Missing ontology or mapping (maps to HTTP 404)."""


class OntologyConflictError(OntologyError):
    """Duplicate ontology key (maps to HTTP 409)."""


class OntologyStoreError(OntologyError):
    """Backend / lake failure (maps to HTTP 503)."""

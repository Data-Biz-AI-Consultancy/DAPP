"""Errors for the durable agent KV store."""

from __future__ import annotations


class StateError(Exception):
    """Base class for state KV failures."""


class StateValidationError(StateError):
    """Invalid namespace, key, value, or TTL (maps to HTTP 400)."""


class StateNotFoundError(StateError):
    """Missing or expired key (maps to HTTP 404)."""


class StateStoreError(StateError):
    """Backend / database failure (maps to HTTP 503)."""

"""Errors for the durable agent soul / config store."""

from __future__ import annotations


class ConfigError(Exception):
    """Base class for config / soul failures."""


class ConfigValidationError(ConfigError):
    """Invalid instance_id or soul payload (maps to HTTP 400)."""


class ConfigNotFoundError(ConfigError):
    """Missing soul for instance (maps to HTTP 404)."""


class ConfigStoreError(ConfigError):
    """Backend / database failure (maps to HTTP 503)."""

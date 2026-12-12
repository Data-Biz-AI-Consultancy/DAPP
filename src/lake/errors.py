"""Domain errors for private lake operations."""

from __future__ import annotations


class LakeError(Exception):
    """Base lake error."""


class LakeNotConfiguredError(LakeError):
    """Lake S3 (or query engine) is not configured."""


class LakeValidationError(LakeError):
    """Invalid lake request input."""


class LakeObjectMissingError(LakeError):
    """Requested lake object does not exist."""


class LakeQueryUnavailableError(LakeError):
    """Iceberg / DuckDB lake query path is not available yet."""

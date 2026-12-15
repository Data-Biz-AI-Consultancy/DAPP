"""Errors for DAPP backup assembly / upload."""

from __future__ import annotations


class BackupError(Exception):
    """Base class for backup failures."""


class BackupValidationError(BackupError):
    """Invalid input or size cap (maps to HTTP 400)."""


class BackupNotConfiguredError(BackupError):
    """Lake / dependency misconfiguration (maps to HTTP 503)."""


class BackupStoreError(BackupError):
    """Assembly or store failure (maps to HTTP 503)."""

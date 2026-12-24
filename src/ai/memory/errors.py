"""Shared memory errors and log/response redaction."""

from __future__ import annotations

import re

_URL_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+.-]*://\S+")


class MemoryStoreError(RuntimeError):
    """Memory store operation failed. The message is safe to return to callers."""


class UnknownSourceError(ValueError):
    """Caller named a memory source outside the memory allowlist."""


class UnknownTaxonomyError(ValueError):
    """Caller named a memory taxonomy label outside the closed set."""


class UnknownExportTableError(ValueError):
    """Caller named an export table alias outside the allowlist."""


class ExportFormatError(ValueError):
    """Caller requested an unsupported or incompatible export format."""


class EmbeddingDimError(ValueError):
    """Encoder returned a vector that is not 768-dimensional."""


def redact(value: object) -> str:
    """Strip URLs (they can carry DB passwords) from a message."""
    text = _URL_RE.sub("[redacted]", str(value))
    return " ".join(text.split())

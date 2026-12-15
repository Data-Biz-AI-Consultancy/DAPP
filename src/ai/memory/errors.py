"""Shared memory errors and log/response redaction."""

from __future__ import annotations

import re

_URL_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+.-]*://\S+")


class MemoryStoreError(RuntimeError):
    """VectorDB operation failed. The message is safe to return to callers."""


class UnknownSourceError(ValueError):
    """Caller named a memory source outside the memory allowlist."""


class UnknownExportTableError(ValueError):
    """Caller named an export table alias outside the allowlist."""


class ExportFormatError(ValueError):
    """Caller requested an unsupported or incompatible export format."""


class EmbeddingDimError(ValueError):
    """Encoder returned a vector that is not 768-dimensional."""


class LlmNotConfiguredError(RuntimeError):
    """OPENAI_API_KEY (or equivalent) is missing for LLM memory jobs."""


def redact(value: object) -> str:
    """Strip URLs (they can carry DB passwords) from a message."""
    text = _URL_RE.sub("[redacted]", str(value))
    return " ".join(text.split())

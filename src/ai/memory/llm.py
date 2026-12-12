"""Thin OpenAI client for memory distill / episodic extraction."""

from __future__ import annotations

import json
import logging
import os
from typing import Any

from src.ai.memory.errors import LlmNotConfiguredError, MemoryStoreError

logger = logging.getLogger("dapp.memory.llm")

_DEFAULT_MODEL = "gpt-4o-mini"


def require_openai_api_key() -> str:
    key = (os.getenv("OPENAI_API_KEY") or "").strip()
    if not key:
        raise LlmNotConfiguredError(
            "OPENAI_API_KEY is not configured for memory distill/episodic jobs"
        )
    return key


def openai_model() -> str:
    return (os.getenv("OPENAI_MODEL") or "").strip() or _DEFAULT_MODEL


def chat_json(system: str, user: str) -> dict[str, Any]:
    """Call OpenAI chat completions and parse a JSON object response."""
    api_key = require_openai_api_key()
    model = openai_model()
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise MemoryStoreError("openai package is not installed") from exc

    try:
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        content = (response.choices[0].message.content or "").strip()
    except LlmNotConfiguredError:
        raise
    except Exception as exc:
        logger.warning("openai chat failed: %s", type(exc).__name__)
        raise MemoryStoreError("OpenAI memory extraction failed") from exc

    if not content:
        raise MemoryStoreError("OpenAI returned an empty response")
    try:
        payload = json.loads(content)
    except json.JSONDecodeError as exc:
        raise MemoryStoreError("OpenAI returned invalid JSON") from exc
    if not isinstance(payload, dict):
        raise MemoryStoreError("OpenAI JSON must be an object")
    return payload

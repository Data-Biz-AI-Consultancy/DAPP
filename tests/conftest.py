"""Shared pytest fixtures for DAPP API tests."""

from __future__ import annotations

import os

# Block accidental model downloads if a test reaches the embedder.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

import pytest
from fastapi.testclient import TestClient

from src.api.main import app


@pytest.fixture
def api_key(monkeypatch):
    key = "test-suite-key"
    monkeypatch.setenv("DAPP_API_KEY", key)
    monkeypatch.setenv("DAPP_ENV", "development")
    return key


@pytest.fixture(scope="session")
def client():
    """One TestClient for the session.

    The MCP session manager rejects a second ``run()``, and each TestClient
    enter/exit drives the FastAPI lifespan.
    """
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers(api_key):
    return {"X-API-Key": api_key}

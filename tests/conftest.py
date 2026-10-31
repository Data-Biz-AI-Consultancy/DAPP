"""Shared pytest fixtures for DAPP API tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.api.main import app


@pytest.fixture
def api_key(monkeypatch):
    key = "test-suite-key"
    monkeypatch.setenv("DAPP_API_KEY", key)
    monkeypatch.setenv("DAPP_ENV", "development")
    return key


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def auth_headers(api_key):
    return {"X-API-Key": api_key}

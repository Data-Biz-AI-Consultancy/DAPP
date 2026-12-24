"""Shared pytest fixtures for DAPP API tests."""

from __future__ import annotations

import os

# Block accidental model downloads if a test reaches the embedder.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
# Default agent planes to in-process stores (no lake / no Postgres).
os.environ.setdefault("MEMORY_BACKEND", "memory")
os.environ.setdefault("CONFIG_SOUL_BACKEND", "memory")
os.environ.setdefault("STATE_KV_BACKEND", "memory")
os.environ.setdefault("ONTOLOGY_BACKEND", "memory")

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.ai.config.factory import clear_soul_store_cache
from src.ai.memory.lake_store import clear_memory_store_cache
from src.ai.ontology.factory import clear_ontology_store_cache
from src.ai.skills.index import use_memory_index
from src.ai.state.factory import clear_agent_kv_store_cache
from src.ai.vectordb.bootstrap import reset_schema_ready
from src.utils.db_clients import clear_vector_db_engine_cache


@pytest.fixture(autouse=True)
def _reset_agent_stores():
    clear_soul_store_cache()
    clear_agent_kv_store_cache()
    clear_memory_store_cache()
    clear_ontology_store_cache()
    clear_vector_db_engine_cache()
    reset_schema_ready()
    use_memory_index(True)
    yield
    clear_soul_store_cache()
    clear_agent_kv_store_cache()
    clear_memory_store_cache()
    clear_ontology_store_cache()
    clear_vector_db_engine_cache()
    reset_schema_ready()
    use_memory_index(True)


@pytest.fixture
def api_key(monkeypatch):
    key = "test-suite-key"
    monkeypatch.setenv("DAPP_API_KEY", key)
    monkeypatch.setenv("DAPP_ENV", "development")
    return key


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def auth_headers(api_key):
    return {"X-API-Key": api_key}

"""Durable /config/soul routes."""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from src.ai.config.factory import clear_soul_store_cache
from src.ai.config.store import InMemorySoulStore
from src.ai.config.validation import MAX_PAYLOAD_BYTES


@pytest.fixture
def soul_store(monkeypatch):
    monkeypatch.setenv("CONFIG_SOUL_BACKEND", "memory")
    monkeypatch.delenv("HERMES_INSTANCE_ID", raising=False)
    clear_soul_store_cache()
    yield
    clear_soul_store_cache()


def test_config_soul_routes_require_auth(client, api_key, soul_store):
    assert client.get("/config/soul").status_code == 401
    assert (
        client.put(
            "/config/soul",
            json={"system_prompt": "hi"},
        ).status_code
        == 401
    )


def test_config_soul_put_get(client, auth_headers, soul_store):
    body = {
        "system_prompt": "You are DAPP.",
        "persona": {"tone": "direct"},
        "routing": {"default": "ricc"},
        "metadata": {"version": 1},
    }
    put = client.put("/config/soul", headers=auth_headers, json=body)
    assert put.status_code == 200, put.text
    payload = put.json()
    assert payload["instance_id"] == "default"
    assert payload["payload"]["system_prompt"] == body["system_prompt"]
    assert payload["payload"]["persona"] == body["persona"]
    assert payload["updated_at"] is not None

    got = client.get("/config/soul", headers=auth_headers)
    assert got.status_code == 200
    assert got.json()["payload"] == payload["payload"]


def test_config_soul_instance_id_query(client, auth_headers, soul_store):
    put = client.put(
        "/config/soul",
        headers=auth_headers,
        params={"instance_id": "la-passione"},
        json={"system_prompt": "instance soul"},
    )
    assert put.status_code == 200
    assert put.json()["instance_id"] == "la-passione"

    missing = client.get("/config/soul", headers=auth_headers)
    assert missing.status_code == 404

    got = client.get(
        "/config/soul",
        headers=auth_headers,
        params={"instance_id": "la-passione"},
    )
    assert got.status_code == 200
    assert got.json()["payload"]["system_prompt"] == "instance soul"


def test_config_soul_uses_hermes_instance_id_env(
    client, auth_headers, soul_store, monkeypatch
):
    monkeypatch.setenv("HERMES_INSTANCE_ID", "from-env")
    put = client.put(
        "/config/soul",
        headers=auth_headers,
        json={"system_prompt": "env default"},
    )
    assert put.status_code == 200
    assert put.json()["instance_id"] == "from-env"

    got = client.get("/config/soul", headers=auth_headers)
    assert got.status_code == 200
    assert got.json()["instance_id"] == "from-env"


def test_config_soul_missing_404(client, auth_headers, soul_store):
    assert client.get("/config/soul", headers=auth_headers).status_code == 404


def test_config_soul_missing_system_prompt_400(client, auth_headers, soul_store):
    resp = client.put("/config/soul", headers=auth_headers, json={"persona": {}})
    assert resp.status_code == 422  # pydantic required field


def test_config_soul_empty_system_prompt_400(client, auth_headers, soul_store):
    resp = client.put(
        "/config/soul",
        headers=auth_headers,
        json={"system_prompt": "   "},
    )
    assert resp.status_code == 400
    assert "system_prompt" in resp.json()["detail"].lower()


def test_config_soul_invalid_optional_dict_400(client, auth_headers, soul_store):
    resp = client.put(
        "/config/soul",
        headers=auth_headers,
        json={"system_prompt": "ok", "persona": "not-a-dict"},
    )
    assert resp.status_code == 422


def test_config_soul_oversized_payload_400(client, auth_headers, soul_store):
    huge = "x" * (MAX_PAYLOAD_BYTES + 1)
    resp = client.put(
        "/config/soul",
        headers=auth_headers,
        json={"system_prompt": huge},
    )
    assert resp.status_code == 400
    assert "bytes" in resp.json()["detail"].lower()


def test_validate_soul_helpers():
    from src.ai.config.errors import ConfigValidationError
    from src.ai.config.validation import (
        default_instance_id,
        validate_instance_id,
        validate_soul_payload,
    )

    assert default_instance_id() == "default"
    assert validate_instance_id(None) == "default"
    assert validate_instance_id("  agent-1  ") == "agent-1"

    with pytest.raises(ConfigValidationError):
        validate_instance_id("bad id")
    with pytest.raises(ConfigValidationError):
        validate_soul_payload({"system_prompt": ""})
    with pytest.raises(ConfigValidationError):
        validate_soul_payload({"system_prompt": "ok", "persona": []})  # type: ignore[dict-item]
    with pytest.raises(ConfigValidationError, match="unknown"):
        validate_soul_payload({"system_prompt": "ok", "extra": 1})

    ok = validate_soul_payload(
        {
            "system_prompt": "hi",
            "persona": {"a": 1},
            "routing": None,
        }
    )
    assert ok == {"system_prompt": "hi", "persona": {"a": 1}}


def test_factory_selects_memory_and_lake(monkeypatch):
    from src.ai.config import factory
    from src.ai.config.store import InMemorySoulStore, LakeSoulStore

    factory.clear_soul_store_cache()
    monkeypatch.setenv("CONFIG_SOUL_BACKEND", "memory")
    assert isinstance(factory.get_soul_store(), InMemorySoulStore)

    factory.clear_soul_store_cache()
    monkeypatch.setenv("CONFIG_SOUL_BACKEND", "lake")
    assert isinstance(factory.get_soul_store(), LakeSoulStore)

    factory.clear_soul_store_cache()
    monkeypatch.setenv("CONFIG_SOUL_BACKEND", "weird")
    with pytest.raises(RuntimeError, match="Unknown CONFIG_SOUL_BACKEND"):
        factory.get_soul_store()
    factory.clear_soul_store_cache()


def test_lake_store_put_get(monkeypatch):
    from src.ai.config.store import LakeSoulStore

    stored: dict[str, bytes] = {}

    monkeypatch.setenv("LAKE_S3_ENDPOINT", "http://localhost:9000")
    monkeypatch.setenv("LAKE_S3_ACCESS_KEY", "a")
    monkeypatch.setenv("LAKE_S3_SECRET_KEY", "b")
    monkeypatch.setenv("LAKE_S3_BUCKET", "dapp-private")

    def fake_put(key, body, *, content_type="application/octet-stream", metadata=None):
        stored[key] = body
        return key

    def fake_get(key):
        if key not in stored:
            from src.utils.lake_s3 import LakeObjectNotFoundError

            raise LakeObjectNotFoundError(key)
        return stored[key], {"content_type": "application/json"}

    monkeypatch.setattr("src.ai.config.store.lake_s3.lake_configured", lambda: True)
    monkeypatch.setattr("src.ai.config.store.lake_s3.put_bytes", fake_put)
    monkeypatch.setattr("src.ai.config.store.lake_s3.get_bytes", fake_get)

    store = LakeSoulStore()
    put = store.put({"system_prompt": "hi"})
    assert put["payload"]["system_prompt"] == "hi"
    got = store.get()
    assert got["instance_id"] == "default"
    assert got["payload"]["system_prompt"] == "hi"


def test_lake_store_get_not_found(monkeypatch):
    from src.ai.config.errors import ConfigNotFoundError
    from src.ai.config.store import LakeSoulStore
    from src.utils.lake_s3 import LakeObjectNotFoundError

    monkeypatch.setattr("src.ai.config.store.lake_s3.lake_configured", lambda: True)
    monkeypatch.setattr(
        "src.ai.config.store.lake_s3.get_bytes",
        lambda key: (_ for _ in ()).throw(LakeObjectNotFoundError(key)),
    )

    store = LakeSoulStore()
    with pytest.raises(ConfigNotFoundError):
        store.get("missing")


def test_in_memory_store_roundtrip(soul_store):
    from src.ai.config.factory import get_soul_store

    store = get_soul_store()
    assert isinstance(store, InMemorySoulStore)
    put = store.put({"system_prompt": "local"}, instance_id="unit")
    assert put["instance_id"] == "unit"
    assert store.get("unit")["payload"]["system_prompt"] == "local"


def test_config_docs_contract():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    readme = (root / "README.md").read_text(encoding="utf-8")
    assert "/config/soul" in readme

    auth = (root / ".agents" / "skills" / "dapp-api-auth" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "/config/*" in auth or "/config/soul" in auth

    lake_memory = (
        root / ".agents" / "skills" / "dapp-lake-memory" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "config/soul.json" in lake_memory or "/config/soul" in lake_memory

    agents = (root / "AGENTS.md").read_text(encoding="utf-8")
    assert "/config" in agents

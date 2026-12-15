"""Durable /state KV routes."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from src.ai.state.factory import clear_agent_kv_store_cache
from src.ai.state.store import InMemoryAgentKvStore
from src.ai.state.validation import MAX_VALUE_BYTES


@pytest.fixture
def state_store(monkeypatch):
    monkeypatch.setenv("STATE_KV_BACKEND", "memory")
    clear_agent_kv_store_cache()
    yield
    clear_agent_kv_store_cache()


def test_state_routes_require_auth(client, api_key, state_store):
    assert client.get("/state/demo").status_code == 401
    assert client.get("/state/demo/key").status_code == 401
    assert client.get("/state/export").status_code == 401
    assert (
        client.put("/state/demo/key", json={"value": {"x": 1}}).status_code == 401
    )
    assert client.delete("/state/demo/key").status_code == 401


def test_state_export_json_and_jsonl(client, auth_headers, state_store):
    import json

    client.put(
        "/state/agent-a/k1",
        headers=auth_headers,
        json={"value": {"a": 1}},
    )
    client.put(
        "/state/agent-b/k2",
        headers=auth_headers,
        json={"value": "beta"},
    )

    all_json = client.get("/state/export", headers=auth_headers)
    assert all_json.status_code == 200, all_json.text
    assert all_json.headers["content-type"].startswith("application/json")
    payload = all_json.json()
    assert isinstance(payload, list)
    assert len(payload) == 2
    by_ns = {item["namespace"]: item for item in payload}
    assert by_ns["agent-a"]["key"] == "k1"
    assert by_ns["agent-a"]["value"] == {"a": 1}
    assert by_ns["agent-b"]["value"] == "beta"
    for item in payload:
        assert "updated_at" in item
        assert "expires_at" in item

    filtered = client.get(
        "/state/export",
        headers=auth_headers,
        params={"namespace": "agent-a"},
    )
    assert filtered.status_code == 200
    only_a = filtered.json()
    assert len(only_a) == 1
    assert only_a[0]["namespace"] == "agent-a"
    assert only_a[0]["key"] == "k1"

    jsonl = client.get(
        "/state/export",
        headers=auth_headers,
        params={"format": "jsonl"},
    )
    assert jsonl.status_code == 200, jsonl.text
    assert "ndjson" in jsonl.headers["content-type"]
    lines = [ln for ln in jsonl.text.splitlines() if ln.strip()]
    assert len(lines) == 2
    parsed = [json.loads(ln) for ln in lines]
    assert {p["namespace"] for p in parsed} == {"agent-a", "agent-b"}
    for p in parsed:
        assert "key" in p and "value" in p and "updated_at" in p


def test_state_export_skips_expired(client, auth_headers, state_store):
    from src.ai.state.factory import get_agent_kv_store

    store = get_agent_kv_store()
    assert isinstance(store, InMemoryAgentKvStore)

    client.put(
        "/state/exp-ns/alive",
        headers=auth_headers,
        json={"value": 1},
    )
    client.put(
        "/state/exp-ns/dead",
        headers=auth_headers,
        json={"value": 2, "ttl_seconds": 60},
    )
    store._data[("exp-ns", "dead")]["expires_at"] = (
        datetime.now(timezone.utc) - timedelta(seconds=1)
    )

    exported = client.get(
        "/state/export",
        headers=auth_headers,
        params={"namespace": "exp-ns"},
    )
    assert exported.status_code == 200
    items = exported.json()
    assert len(items) == 1
    assert items[0]["key"] == "alive"
    assert ("exp-ns", "dead") not in store._data


def test_state_put_get_list_delete(client, auth_headers, state_store):
    ns = "agent-session"
    key = "scratch-pad"
    body = {"value": {"step": 1, "note": "hello"}, "ttl_seconds": 3600}

    put = client.put(f"/state/{ns}/{key}", headers=auth_headers, json=body)
    assert put.status_code == 200, put.text
    payload = put.json()
    assert payload["namespace"] == ns
    assert payload["key"] == key
    assert payload["value"] == body["value"]
    assert payload["expires_at"] is not None

    got = client.get(f"/state/{ns}/{key}", headers=auth_headers)
    assert got.status_code == 200
    assert got.json()["value"] == body["value"]

    listed = client.get(f"/state/{ns}", headers=auth_headers)
    assert listed.status_code == 200
    items = listed.json()
    assert len(items) == 1
    assert items[0]["key"] == key
    assert "value" not in items[0] or items[0].get("value") is None

    listed_vals = client.get(
        f"/state/{ns}",
        headers=auth_headers,
        params={"include_values": "true"},
    )
    assert listed_vals.status_code == 200
    assert listed_vals.json()[0]["value"] == body["value"]

    deleted = client.delete(f"/state/{ns}/{key}", headers=auth_headers)
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True
    assert client.get(f"/state/{ns}/{key}", headers=auth_headers).status_code == 404


def test_state_ttl_expiry_lazy_delete(client, auth_headers, state_store):
    from src.ai.state.factory import get_agent_kv_store

    store = get_agent_kv_store()
    assert isinstance(store, InMemoryAgentKvStore)

    ns = "ttl-ns"
    key = "ephemeral"
    put = client.put(
        f"/state/{ns}/{key}",
        headers=auth_headers,
        json={"value": "soon-gone", "ttl_seconds": 60},
    )
    assert put.status_code == 200

    # Force expiry without waiting.
    entry = store._data[(ns, key)]
    entry["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)

    missing = client.get(f"/state/{ns}/{key}", headers=auth_headers)
    assert missing.status_code == 404
    assert (ns, key) not in store._data

    listed = client.get(f"/state/{ns}", headers=auth_headers)
    assert listed.status_code == 200
    assert listed.json() == []


def test_state_oversized_value_400(client, auth_headers, state_store):
    huge = "x" * (MAX_VALUE_BYTES + 1)
    resp = client.put(
        "/state/ns/big-key",
        headers=auth_headers,
        json={"value": huge},
    )
    assert resp.status_code == 400
    assert "bytes" in resp.json()["detail"].lower()


def test_state_invalid_slug_400(client, auth_headers, state_store):
    resp = client.put(
        "/state/Bad_NS/ok-key",
        headers=auth_headers,
        json={"value": 1},
    )
    assert resp.status_code == 400

    resp = client.put(
        "/state/ok-ns/Not_Ok",
        headers=auth_headers,
        json={"value": 1},
    )
    assert resp.status_code == 400


def test_state_missing_key_404(client, auth_headers, state_store):
    assert (
        client.get("/state/empty-ns/missing", headers=auth_headers).status_code == 404
    )


def test_state_delete_idempotent(client, auth_headers, state_store):
    resp = client.delete("/state/empty-ns/missing", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["deleted"] is False


def test_validate_slug_and_ttl_helpers():
    from src.ai.state.errors import StateValidationError
    from src.ai.state.validation import (
        MAX_TTL_SECONDS,
        validate_key,
        validate_namespace,
        validate_ttl_seconds,
        validate_value_size,
    )

    assert validate_namespace("agent-session") == "agent-session"
    assert validate_key("scratch-pad") == "scratch-pad"

    with pytest.raises(StateValidationError):
        validate_namespace("")
    with pytest.raises(StateValidationError):
        validate_key("Bad_Key")
    with pytest.raises(StateValidationError):
        validate_ttl_seconds(0)
    with pytest.raises(StateValidationError):
        validate_ttl_seconds(True)  # type: ignore[arg-type]
    with pytest.raises(StateValidationError):
        validate_ttl_seconds(MAX_TTL_SECONDS + 1)
    assert validate_ttl_seconds(None) is None
    assert validate_ttl_seconds(60) == 60

    with pytest.raises(StateValidationError, match="JSON"):
        validate_value_size(object())


def test_factory_selects_memory_and_lake(monkeypatch):
    from src.ai.state import factory
    from src.ai.state.store import InMemoryAgentKvStore, LakeAgentKvStore

    factory.clear_agent_kv_store_cache()
    monkeypatch.setenv("STATE_KV_BACKEND", "memory")
    assert isinstance(factory.get_agent_kv_store(), InMemoryAgentKvStore)

    factory.clear_agent_kv_store_cache()
    monkeypatch.setenv("STATE_KV_BACKEND", "lake")
    assert isinstance(factory.get_agent_kv_store(), LakeAgentKvStore)

    factory.clear_agent_kv_store_cache()
    monkeypatch.setenv("STATE_KV_BACKEND", "weird")
    with pytest.raises(RuntimeError, match="Unknown STATE_KV_BACKEND"):
        factory.get_agent_kv_store()
    factory.clear_agent_kv_store_cache()


def test_lake_store_put_get_delete_list(monkeypatch):
    from src.ai.state.store import LakeAgentKvStore

    stored: dict[str, bytes] = {}

    def fake_put(key, body, *, content_type="application/octet-stream", metadata=None):
        stored[key] = body
        return key

    def fake_get(key):
        if key not in stored:
            from src.utils.lake_s3 import LakeObjectNotFoundError

            raise LakeObjectNotFoundError(key)
        return stored[key], {"content_type": "application/json"}

    def fake_list(prefix, *, max_keys=1000, continuation_token=None, delimiter=None):
        objects = [
            {"key": k, "size": len(v)}
            for k, v in stored.items()
            if k.startswith(prefix)
        ]
        return {
            "objects": objects,
            "prefix": prefix,
            "is_truncated": False,
            "next_continuation_token": None,
            "common_prefixes": [],
        }

    def fake_head(key):
        return {"key": key} if key in stored else None

    def fake_delete(key):
        stored.pop(key, None)

    monkeypatch.setattr("src.ai.state.store.lake_s3.lake_configured", lambda: True)
    monkeypatch.setattr("src.ai.state.store.lake_s3.put_bytes", fake_put)
    monkeypatch.setattr("src.ai.state.store.lake_s3.get_bytes", fake_get)
    monkeypatch.setattr("src.ai.state.store.lake_s3.list_keys", fake_list)
    monkeypatch.setattr("src.ai.state.store.lake_s3.head_key", fake_head)
    monkeypatch.setattr("src.ai.state.store.lake_s3.delete_key", fake_delete)

    store = LakeAgentKvStore()
    put = store.put("ns", "k1", {"ok": True})
    assert put["value"] == {"ok": True}
    got = store.get("ns", "k1")
    assert got["key"] == "k1"
    listed = store.list_keys("ns")
    assert len(listed) == 1
    deleted = store.delete("ns", "k1")
    assert deleted["deleted"] is True


def test_state_docs_contract():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    readme = (root / "README.md").read_text(encoding="utf-8")
    assert "/state/{namespace}/{key}" in readme
    assert "include_values" in readme
    assert "/state/export" in readme

    auth = (root / ".agents" / "skills" / "dapp-api-auth" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "/state/*" in auth
    assert "/state/export" in auth

    agents = (root / "AGENTS.md").read_text(encoding="utf-8")
    assert "/state" in agents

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


def test_factory_selects_memory_and_postgres(monkeypatch):
    from src.ai.state import factory
    from src.ai.state.store import InMemoryAgentKvStore, PostgresAgentKvStore

    factory.clear_agent_kv_store_cache()
    monkeypatch.setenv("STATE_KV_BACKEND", "memory")
    assert isinstance(factory.get_agent_kv_store(), InMemoryAgentKvStore)

    factory.clear_agent_kv_store_cache()
    monkeypatch.setenv("STATE_KV_BACKEND", "postgres")
    assert isinstance(factory.get_agent_kv_store(), PostgresAgentKvStore)

    factory.clear_agent_kv_store_cache()
    monkeypatch.setenv("STATE_KV_BACKEND", "weird")
    with pytest.raises(RuntimeError, match="Unknown STATE_KV_BACKEND"):
        factory.get_agent_kv_store()
    factory.clear_agent_kv_store_cache()


def test_postgres_store_put_get_delete_list(monkeypatch):
    from datetime import datetime, timezone
    from unittest.mock import MagicMock

    from src.ai.state.store import PostgresAgentKvStore

    now = datetime.now(timezone.utc)
    put_row = {
        "namespace": "ns",
        "key": "k1",
        "value": {"ok": True},
        "updated_at": now,
        "expires_at": None,
    }
    get_row = dict(put_row)
    list_rows = [
        {
            "namespace": "ns",
            "key": "k1",
            "updated_at": now,
            "expires_at": None,
        }
    ]

    conn = MagicMock()
    # put → one(); get → first(); delete → rowcount; list → delete then all()
    execute_results = [
        MagicMock(**{"mappings.return_value.one.return_value": put_row}),
        MagicMock(**{"mappings.return_value.first.return_value": get_row}),
        MagicMock(rowcount=1),
        MagicMock(),  # expired cleanup delete
        MagicMock(**{"mappings.return_value.all.return_value": list_rows}),
    ]
    conn.execute.side_effect = execute_results

    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value = conn
    engine.connect.return_value.__exit__.return_value = None
    # begin() used as context manager on the connection
    begin_cm = MagicMock()
    begin_cm.__enter__.return_value = None
    begin_cm.__exit__.return_value = None
    conn.begin.return_value = begin_cm

    monkeypatch.setattr(
        "src.ai.state.store.get_vector_db_engine", lambda: engine
    )

    store = PostgresAgentKvStore()
    put = store.put("ns", "k1", {"ok": True})
    assert put["value"] == {"ok": True}

    got = store.get("ns", "k1")
    assert got["key"] == "k1"

    deleted = store.delete("ns", "k1")
    assert deleted["deleted"] is True

    listed = store.list_keys("ns")
    assert listed == [
        {
            "namespace": "ns",
            "key": "k1",
            "updated_at": now,
            "expires_at": None,
        }
    ]


def test_postgres_store_export_all(monkeypatch):
    from datetime import datetime, timezone
    from unittest.mock import MagicMock

    from src.ai.state.store import PostgresAgentKvStore

    now = datetime.now(timezone.utc)
    export_rows = [
        {
            "namespace": "ns-a",
            "key": "k1",
            "value": {"ok": True},
            "updated_at": now,
            "expires_at": None,
        },
        {
            "namespace": "ns-b",
            "key": "k2",
            "value": 2,
            "updated_at": now,
            "expires_at": None,
        },
    ]
    filtered_rows = [export_rows[0]]

    conn = MagicMock()
    conn.execute.side_effect = [
        MagicMock(),  # global expired cleanup
        MagicMock(**{"mappings.return_value.all.return_value": export_rows}),
        MagicMock(),  # namespace expired cleanup
        MagicMock(**{"mappings.return_value.all.return_value": filtered_rows}),
    ]
    begin_cm = MagicMock()
    begin_cm.__enter__.return_value = None
    begin_cm.__exit__.return_value = None
    conn.begin.return_value = begin_cm
    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value = conn
    engine.connect.return_value.__exit__.return_value = None
    monkeypatch.setattr(
        "src.ai.state.store.get_vector_db_engine", lambda: engine
    )

    store = PostgresAgentKvStore()
    all_rows = store.export_all()
    assert len(all_rows) == 2
    assert all_rows[0]["value"] == {"ok": True}

    filtered = store.export_all("ns-a")
    assert len(filtered) == 1
    assert filtered[0]["namespace"] == "ns-a"
    assert conn.execute.call_count == 4


def test_postgres_store_get_lazy_deletes_expired(monkeypatch):
    from datetime import datetime, timedelta, timezone
    from unittest.mock import MagicMock

    from src.ai.state.errors import StateNotFoundError
    from src.ai.state.store import PostgresAgentKvStore

    expired = {
        "namespace": "ns",
        "key": "old",
        "value": 1,
        "updated_at": datetime.now(timezone.utc),
        "expires_at": datetime.now(timezone.utc) - timedelta(seconds=1),
    }
    conn = MagicMock()
    conn.execute.side_effect = [
        MagicMock(**{"mappings.return_value.first.return_value": expired}),
        MagicMock(rowcount=1),
    ]
    begin_cm = MagicMock()
    begin_cm.__enter__.return_value = None
    begin_cm.__exit__.return_value = None
    conn.begin.return_value = begin_cm
    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value = conn
    engine.connect.return_value.__exit__.return_value = None
    monkeypatch.setattr(
        "src.ai.state.store.get_vector_db_engine", lambda: engine
    )

    store = PostgresAgentKvStore()
    with pytest.raises(StateNotFoundError):
        store.get("ns", "old")
    assert conn.execute.call_count == 2
    sql = str(conn.execute.call_args_list[1][0][0])
    assert "DELETE FROM state.agent_kv" in sql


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

    vector = (
        root / ".agents" / "skills" / "dapp-vector-memory" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "state.agent_kv" in vector
    assert "/state" in vector

    agents = (root / "AGENTS.md").read_text(encoding="utf-8")
    assert "/state" in agents
    assert "state.agent_kv" in agents

"""Unit tests for Hermes lake object layout helpers."""

from __future__ import annotations

import pytest

from src.ai import hermes_layout as layout


def test_resolve_instance_id_defaults(monkeypatch):
    monkeypatch.delenv("HERMES_INSTANCE_ID", raising=False)
    assert layout.resolve_instance_id(None) == "default"
    assert layout.resolve_instance_id("  ") == "default"
    assert layout.resolve_instance_id("agent-1") == "agent-1"
    assert layout.resolve_instance_id("/agent-1/") == "agent-1"


def test_hermes_root_and_key(monkeypatch):
    monkeypatch.setenv("HERMES_INSTANCE_ID", "la-passione")
    assert layout.hermes_root() == "hermes/la-passione/"
    assert layout.hermes_key("i1") == "hermes/i1"
    assert layout.hermes_key("i1", "config", "soul.json") == "hermes/i1/config/soul.json"


def test_plane_key_helpers(monkeypatch):
    monkeypatch.delenv("HERMES_INSTANCE_ID", raising=False)
    assert layout.soul_key("demo") == "hermes/demo/config/soul.json"
    assert layout.state_key("ns", "k1", "demo") == "hermes/demo/state/ns/k1.json"
    assert layout.state_prefix("ns", "demo") == "hermes/demo/state/ns/"
    assert layout.state_prefix(instance_id="demo") == "hermes/demo/state/"
    assert layout.memories_prefix("staging", "demo") == "hermes/demo/memories/staging/"
    assert layout.staging_key("abc", "demo") == "hermes/demo/memories/staging/abc.json"
    assert (
        layout.embedding_key("agent_memories", "row1", "demo")
        == "hermes/demo/memories/embeddings/agent_memories/row1.json"
    )
    assert layout.embeddings_prefix("agent_memories", "demo") == (
        "hermes/demo/memories/embeddings/agent_memories/"
    )
    assert layout.embeddings_prefix(instance_id="demo") == (
        "hermes/demo/memories/embeddings/"
    )
    assert layout.fact_key("f1", "demo") == "hermes/demo/memories/facts/f1.json"
    assert layout.event_key("e1", "demo") == "hermes/demo/memories/events/e1.json"
    assert (
        layout.skill_embedding_key("demo-skill", "demo")
        == "hermes/demo/skills/_embeddings/demo-skill.json"
    )
    assert layout.skill_embeddings_prefix("demo") == "hermes/demo/skills/_embeddings/"
    assert layout.ontology_prefix("demo") == "hermes/demo/ontology/"
    assert (
        layout.ontology_file_key("biz", ".ttl", "demo")
        == "hermes/demo/ontology/biz.ttl"
    )
    assert layout.ontology_meta_key("biz", "demo") == "hermes/demo/ontology/biz.meta.json"
    assert layout.ontology_mappings_key("demo") == "hermes/demo/ontology/mappings.json"


def test_assert_safe_segment():
    assert layout.assert_safe_segment("ok-name_1") == "ok-name_1"
    with pytest.raises(ValueError, match="invalid segment"):
        layout.assert_safe_segment("../bad")
    with pytest.raises(ValueError, match="invalid segment"):
        layout.assert_safe_segment("")


def test_memory_backend(monkeypatch):
    monkeypatch.delenv("MEMORY_BACKEND", raising=False)
    assert layout.memory_backend() == "postgres"
    monkeypatch.setenv("MEMORY_BACKEND", "pgvector")
    assert layout.memory_backend() == "postgres"
    monkeypatch.setenv("MEMORY_BACKEND", "lake")
    with pytest.raises(RuntimeError, match="MEMORY_BACKEND"):
        layout.memory_backend()
    monkeypatch.setenv("MEMORY_BACKEND", "memory")
    assert layout.memory_backend() == "memory"
    monkeypatch.setenv("MEMORY_BACKEND", "nope")
    with pytest.raises(RuntimeError, match="MEMORY_BACKEND"):
        layout.memory_backend()


def test_subtree_kinds_include_park_and_live_planes():
    assert layout.HERMES_SUBTREE_KINDS == {
        "config",
        "state",
        "memories",
        "skills",
        "ontology",
        "backups",
    }

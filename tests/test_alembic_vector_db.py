"""VectorDB Alembic config — no live Postgres required."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory

REPO_ROOT = Path(__file__).resolve().parents[1]
DB_DIR = REPO_ROOT / "src" / "ai" / "vectordb"


def _load_db_url_module():
    path = DB_DIR / "alembic" / "db_url.py"
    spec = importlib.util.spec_from_file_location("dapp_alembic_db_url", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_alembic_ini_and_single_head():
    cfg = Config(str(DB_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(DB_DIR / "alembic"))
    script = ScriptDirectory.from_config(cfg)
    heads = script.get_heads()
    assert heads == ["0007_config_soul"]
    assert script.get_current_head() == "0007_config_soul"
    assert "0005_embeddings_skills" in {
        rev.revision for rev in script.walk_revisions()
    }
    assert "0006_state_agent_kv" in {
        rev.revision for rev in script.walk_revisions()
    }


def test_get_database_url_prefers_vector_env(monkeypatch):
    db_url = _load_db_url_module()
    monkeypatch.setenv("VECTOR_DATABASE_URL", "postgresql://vector/db")
    monkeypatch.setenv("DATABASE_URL", "postgresql://fallback/db")
    monkeypatch.setenv("SOURCE_DATABASE_URL", "postgresql://ops/db")
    assert db_url.get_database_url() == "postgresql://vector/db"


def test_get_database_url_requires_env(monkeypatch):
    db_url = _load_db_url_module()
    monkeypatch.setattr(db_url, "load_local_env", lambda: None)
    monkeypatch.delenv("VECTOR_DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        db_url.get_database_url()


def test_initial_revision_reads_init_sql():
    revision_path = DB_DIR / "alembic" / "versions" / "0001_vector_memory_bootstrap.py"
    text = revision_path.read_text(encoding="utf-8")
    assert "01_extensions_and_schemas.sql" in text
    assert "02_memory_tables.sql" in text
    assert "03_state_tables.sql" in text
    assert "04_config_tables.sql" in text
    assert "connection.execute(text(sql))" in text
    assert 'replace("DROP SCHEMA IF EXISTS public CASCADE;", "")' in text
    assert (DB_DIR / "init" / "00_create_memories_db.sh").is_file()
    for name in (
        "01_extensions_and_schemas.sql",
        "02_memory_tables.sql",
        "03_state_tables.sql",
        "04_config_tables.sql",
    ):
        assert (DB_DIR / "init" / "memory" / name).is_file()
    assert ' / "memory"' in text or "/memory" in text
    agent_sql = (DB_DIR / "init" / "memory" / "02_memory_tables.sql").read_text(
        encoding="utf-8"
    )
    assert "staging.agent_memories" in agent_sql
    assert "embeddings.agent_memories" in agent_sql
    assert "embeddings.skills" in agent_sql
    assert "ingested_by" in agent_sql
    assert "ingested_by_name" in agent_sql
    assert "staging.notion_pages" not in agent_sql
    assert "staging.substack_posts" not in agent_sql
    assert "staging.linkedin_posts" not in agent_sql
    assert (DB_DIR / "alembic" / "versions" / "0002_agent_memories.py").is_file()
    assert (
        DB_DIR / "alembic" / "versions" / "0003_drop_legacy_memory_sources.py"
    ).is_file()
    assert (
        DB_DIR / "alembic" / "versions" / "0004_agent_memories_ingested_by.py"
    ).is_file()
    assert (DB_DIR / "alembic" / "versions" / "0005_embeddings_skills.py").is_file()


def test_revision_0003_drops_legacy_source_tables():
    path = DB_DIR / "alembic" / "versions" / "0003_drop_legacy_memory_sources.py"
    text = path.read_text(encoding="utf-8")
    assert 'down_revision: Union[str, None] = "0002_agent_memories"' in text
    assert '_LEGACY = ("notion_pages", "substack_posts", "linkedin_posts")' in text
    assert "DROP TABLE IF EXISTS embeddings.{name}" in text
    assert "DROP TABLE IF EXISTS staging.{name}" in text


def test_revision_0004_adds_ingested_by_columns():
    path = DB_DIR / "alembic" / "versions" / "0004_agent_memories_ingested_by.py"
    text = path.read_text(encoding="utf-8")
    assert 'down_revision: Union[str, None] = "0003_drop_legacy_memory_sources"' in text
    assert "ADD COLUMN IF NOT EXISTS ingested_by" in text
    assert "ADD COLUMN IF NOT EXISTS ingested_by_name" in text
    assert "SET NOT NULL" in text
    assert "staging_agent_memories_ingested_by_idx" in text


def test_revision_0006_adds_state_agent_kv():
    path = DB_DIR / "alembic" / "versions" / "0006_state_agent_kv.py"
    text = path.read_text(encoding="utf-8")
    assert 'down_revision: Union[str, None] = "0005_embeddings_skills"' in text
    assert "CREATE SCHEMA IF NOT EXISTS state" in text
    assert "state.agent_kv" in text
    assert "PRIMARY KEY (namespace, key)" in text
    init_state = (DB_DIR / "init" / "memory" / "03_state_tables.sql").read_text(
        encoding="utf-8"
    )
    assert "state.agent_kv" in init_state
    schemas = (DB_DIR / "init" / "memory" / "01_extensions_and_schemas.sql").read_text(
        encoding="utf-8"
    )
    assert "CREATE SCHEMA IF NOT EXISTS state" in schemas


def test_revision_0007_adds_config_soul():
    path = DB_DIR / "alembic" / "versions" / "0007_config_soul.py"
    text = path.read_text(encoding="utf-8")
    assert 'down_revision: Union[str, None] = "0006_state_agent_kv"' in text
    assert "CREATE SCHEMA IF NOT EXISTS config" in text
    assert "config.soul" in text
    assert "PRIMARY KEY (instance_id)" in text
    init_config = (DB_DIR / "init" / "memory" / "04_config_tables.sql").read_text(
        encoding="utf-8"
    )
    assert "config.soul" in init_config
    schemas = (DB_DIR / "init" / "memory" / "01_extensions_and_schemas.sql").read_text(
        encoding="utf-8"
    )
    assert "CREATE SCHEMA IF NOT EXISTS config" in schemas
    assert "state, config" in schemas


def test_alembic_revision_chain_to_head():
    cfg = Config(str(DB_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(DB_DIR / "alembic"))
    script = ScriptDirectory.from_config(cfg)
    revs = list(script.walk_revisions())
    ids = [rev.revision for rev in reversed(revs)]
    assert ids == [
        "0001_vector_memory",
        "0002_agent_memories",
        "0003_drop_legacy_memory_sources",
        "0004_agent_memories_ingested_by",
        "0005_embeddings_skills",
        "0006_state_agent_kv",
        "0007_config_soul",
    ]


def test_revision_0005_adds_embeddings_skills():
    path = DB_DIR / "alembic" / "versions" / "0005_embeddings_skills.py"
    text = path.read_text(encoding="utf-8")
    assert 'down_revision: Union[str, None] = "0004_agent_memories_ingested_by"' in text
    assert "CREATE TABLE IF NOT EXISTS embeddings.skills" in text
    assert "extensions.vector(768)" in text
    assert "DROP TABLE IF EXISTS embeddings.skills" in text


def test_memory_docs_cover_api_contracts():
    """Changed docs/skills stay aligned with the live memory HTTP contract."""
    root = REPO_ROOT
    skill = (root / ".agents" / "skills" / "dapp-vector-memory" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "GET" in skill and "/memory/search" in skill
    assert "ingested_by" in skill and "ingested_by_name" in skill
    assert "agent_memories" in skill
    assert "embeddings.skills" in skill
    assert "state.agent_kv" in skill
    assert "/state" in skill
    assert "MEMORY_SOURCES" in skill
    assert "notion_pages" not in skill or "removed" in skill.lower()

    readme = (root / "README.md").read_text(encoding="utf-8")
    assert "`GET`" in readme and "/memory/search" in readme
    assert "/state/{namespace}/{key}" in readme

    memory_readme = (root / "src" / "ai" / "memory" / "README.md").read_text(
        encoding="utf-8"
    )
    assert "GET /memory/search" in memory_readme

    connectors = (root / "src" / "ai" / "connectors" / "README.md").read_text(
        encoding="utf-8"
    )
    assert "agent_memories" in connectors
    assert "removed" in connectors.lower()

    init_readme = (root / "src" / "ai" / "vectordb" / "init" / "README.md").read_text(
        encoding="utf-8"
    )
    assert "agent_memories" in init_readme

    vectordb_readme = (root / "src" / "ai" / "vectordb" / "README.md").read_text(
        encoding="utf-8"
    )
    assert "0003" in vectordb_readme
    assert "legacy" in vectordb_readme.lower() or "drop" in vectordb_readme.lower()

    mcp_skill = (root / ".agents" / "skills" / "dapp-mcp" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "GET /memory/search" in mcp_skill

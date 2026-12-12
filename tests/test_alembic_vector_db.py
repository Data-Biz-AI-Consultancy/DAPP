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
    assert heads == ["0002_agent_memories"]
    assert script.get_current_head() == "0002_agent_memories"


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
    assert (DB_DIR / "init" / "00_create_memories_db.sh").is_file()
    for name in ("01_extensions_and_schemas.sql", "02_memory_tables.sql"):
        assert (DB_DIR / "init" / "memory" / name).is_file()
    assert ' / "memory"' in text or "/memory" in text
    agent_sql = (DB_DIR / "init" / "memory" / "02_memory_tables.sql").read_text(
        encoding="utf-8"
    )
    assert "staging.agent_memories" in agent_sql
    assert "embeddings.agent_memories" in agent_sql
    assert (DB_DIR / "alembic" / "versions" / "0002_agent_memories.py").is_file()

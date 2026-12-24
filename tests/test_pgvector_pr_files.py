"""PR file contract: every pgvector change has an import or text assertion."""

from __future__ import annotations

import importlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CHANGED_FILES = (
    ".agents/skills/dapp-api-auth/SKILL.md",
    ".agents/skills/dapp-data-plane/SKILL.md",
    ".agents/skills/dapp-lake-memory/SKILL.md",
    ".agents/skills/dapp-mcp/SKILL.md",
    ".agents/skills/dapp-private-lake/SKILL.md",
    ".agents/skills/dapp-vector-memory/SKILL.md",
    ".env.example",
    ".env.production.example",
    "AGENTS.md",
    "CONTRIBUTING.md",
    "Dockerfile",
    "README.md",
    "docker-compose.production.yml",
    "docker-compose.yml",
    "src/ai/connectors/notion/vectordb.py",
    "src/ai/hermes_layout.py",
    "src/ai/memory/README.md",
    "src/ai/memory/embeddings.py",
    "src/ai/memory/errors.py",
    "src/ai/memory/export.py",
    "src/ai/memory/health.py",
    "src/ai/memory/ingest.py",
    "src/ai/memory/lake_store.py",
    "src/ai/memory/pg_store.py",
    "src/ai/memory/search.py",
    "src/ai/memory/sources.py",
    "src/ai/memory/taxonomy.py",
    "src/ai/vectordb/README.md",
    "src/ai/vectordb/__init__.py",
    "src/ai/vectordb/bootstrap.py",
    "src/ai/vectordb/init/00_create_memories_db.sh",
    "src/ai/vectordb/schema.py",
    "src/api/main.py",
    "src/api/routes/memory.py",
    "src/utils/__init__.py",
    "src/utils/db_clients.py",
    "tests/conftest.py",
    "tests/test_health.py",
    "tests/test_hermes_layout.py",
    "tests/test_memory.py",
    "tests/test_memory_export.py",
    "tests/test_memory_service.py",
    "tests/test_pgvector_memory.py",
    "tests/test_utils_db.py",
)

CHANGED_MODULES = (
    "src.ai.connectors.notion.vectordb",
    "src.ai.hermes_layout",
    "src.ai.memory.embeddings",
    "src.ai.memory.errors",
    "src.ai.memory.export",
    "src.ai.memory.health",
    "src.ai.memory.ingest",
    "src.ai.memory.lake_store",
    "src.ai.memory.pg_store",
    "src.ai.memory.search",
    "src.ai.memory.sources",
    "src.ai.memory.taxonomy",
    "src.ai.vectordb",
    "src.ai.vectordb.bootstrap",
    "src.ai.vectordb.schema",
    "src.api.main",
    "src.api.routes.memory",
    "src.utils",
    "src.utils.db_clients",
)


def test_changed_files_exist():
    missing = [path for path in CHANGED_FILES if not (ROOT / path).is_file()]
    assert missing == []


def test_changed_python_modules_import():
    for name in CHANGED_MODULES:
        importlib.import_module(name)


def test_docs_and_env_keep_pgvector_contract():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    contributing = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    memory_readme = (ROOT / "src/ai/memory/README.md").read_text(encoding="utf-8")
    vectordb_readme = (ROOT / "src/ai/vectordb/README.md").read_text(encoding="utf-8")
    env_local = (ROOT / ".env.example").read_text(encoding="utf-8")
    env_prod = (ROOT / ".env.production.example").read_text(encoding="utf-8")
    skills = {
        name: (ROOT / ".agents/skills" / name / "SKILL.md").read_text(encoding="utf-8")
        for name in (
            "dapp-api-auth",
            "dapp-data-plane",
            "dapp-lake-memory",
            "dapp-mcp",
            "dapp-private-lake",
            "dapp-vector-memory",
        )
    }
    for text in (readme, agents, contributing, memory_readme, vectordb_readme):
        assert "pgvector" in text.lower()
    assert "MEMORY_BACKEND=postgres" in env_local
    assert "DATABASE_URL=" in env_local
    assert "POSTGRES_DB=dapp" in env_local
    assert "MEMORY_BACKEND=postgres" in env_prod
    assert "POSTGRES_DB=dapp" in env_prod
    assert "pgvector" in skills["dapp-vector-memory"].lower()
    assert "episodic" in skills["dapp-vector-memory"]
    assert "sensory" in skills["dapp-vector-memory"]
    assert "pgvector" in skills["dapp-data-plane"].lower()
    assert "pgvector" in skills["dapp-lake-memory"].lower()
    assert "pgvector" in skills["dapp-api-auth"].lower()
    assert "/memory/ingest" in skills["dapp-mcp"]
    assert "pgvector" in skills["dapp-private-lake"].lower() or "memories" in skills[
        "dapp-private-lake"
    ]


def test_compose_dockerfile_and_init_pgvector_contract():
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "pgvector" in dockerfile.lower()
    init_sql = (
        ROOT / "src/ai/vectordb/init/00_create_memories_db.sh"
    ).read_text(encoding="utf-8")
    assert "CREATE SCHEMA IF NOT EXISTS memories" in init_sql
    assert "CREATE EXTENSION IF NOT EXISTS vector SCHEMA memories" in init_sql
    assert "DROP SCHEMA IF EXISTS public CASCADE" in init_sql
    for compose_name in ("docker-compose.yml", "docker-compose.production.yml"):
        compose = (ROOT / compose_name).read_text(encoding="utf-8")
        assert "pgvector/pgvector:1.0.0-pg15" in compose, compose_name
        assert "dapp-db:" in compose, compose_name
        assert "./src/ai/vectordb/init:/docker-entrypoint-initdb.d:ro" in compose
        assert "MEMORY_BACKEND:" in compose
        assert "DATABASE_URL:" in compose
        assert "dapp-db:5432/dapp" in compose
        assert "depends_on:" in compose
        assert "condition: service_healthy" in compose


def test_ci_runs_pytest_against_pgvector_service():
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    release = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
    for workflow in (ci, release):
        assert "pgvector/pgvector:1.0.0-pg15" in workflow
        assert "DAPP_TEST_DATABASE_URL" in workflow
        assert "uv run pytest" in workflow
    assert "pull_request:" in ci

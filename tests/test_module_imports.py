"""Import smoke for OLAP / AI connector entrypoints (no network / no DB)."""

import importlib
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
DI = SRC / "olap" / "data_ingestion"
CONNECTORS = SRC / "ai" / "connectors"
MEMORY = SRC / "ai" / "memory"

MEMORY_MODULES = [
    "ingest",
    "embeddings",
    "search",
    "sources",
    "errors",
    "export",
    "taxonomy",
    "health",
    "lake_store",
    "pg_store",
]

OLAP_MODULES = [
    "ingest_buffer",
    "ingest_cdb",
    "ingest_linkedin",
    "ingest_zernio",
    "ingest_nager",
    "ingest_reddit",
    "ingest_meetup",
    "ingest_eurostat",
    "ingest_yahoo_finance_md",
    "ingest_manual",
    "schema_sync",
]


@pytest.mark.parametrize("name", OLAP_MODULES)
def test_import_olap_module(name):
    path = DI / f"{name}.py"
    assert path.is_file()
    if name == "schema_sync":
        importlib.import_module("src.olap.data_ingestion.schema_sync")


@pytest.mark.parametrize("name", MEMORY_MODULES)
def test_import_memory_module(name):
    path = MEMORY / f"{name}.py"
    assert path.is_file(), name
    importlib.import_module(f"src.ai.memory.{name}")


def test_memory_pipeline_entrypoints_exist():
    import ast

    expected = {
        "ingest.py": {"ingest_memories"},
        "search.py": {"search_memories"},
        "export.py": {"iter_memory_export"},
    }
    for filename, fns in expected.items():
        tree = ast.parse((MEMORY / filename).read_text(encoding="utf-8"))
        names = {
            n.name
            for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        assert fns <= names, filename


def test_offload_module_present():
    assert (SRC / "olap" / "offload.py").is_file()
    importlib.import_module("src.olap.offload")


def test_reverse_etl_script_present_legacy():
    """Legacy MD→Postgres CLI remains; public path is POST /run/offload."""
    assert (SRC / "olap" / "reverse_etl.py").is_file()


def test_dbt_lives_under_olap():
    assert (SRC / "olap" / "dbt" / "dbt_project.yml").is_file()
    assert (SRC / "olap" / "dbt" / "profiles.yml").is_file()


def test_vectordb_package_present():
    vectordb = SRC / "ai" / "vectordb"
    for name in ("schema.py", "bootstrap.py", "__init__.py"):
        assert (vectordb / name).is_file(), name
    assert (vectordb / "init" / "00_create_memories_db.sh").is_file()
    importlib.import_module("src.ai.vectordb.bootstrap")
    importlib.import_module("src.ai.vectordb.schema")


def test_connector_notion_package_present():
    notion = CONNECTORS / "notion"
    for name in ("ops.py", "manual.py", "vectordb.py", "__main__.py"):
        assert (notion / name).is_file(), name
    assert (CONNECTORS / "substack.py").is_file()


def test_each_olap_ingest_defines_run_ingestion():
    import ast

    for name in OLAP_MODULES:
        if name == "schema_sync":
            continue
        tree = ast.parse((DI / f"{name}.py").read_text())
        names = {
            n.name
            for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        assert "run_ingestion" in names, name


def test_each_connector_script_has_callable_entry():
    import ast

    for rel in (
        "notion/ops.py",
        "notion/manual.py",
        "notion/vectordb.py",
        "substack.py",
    ):
        tree = ast.parse((CONNECTORS / rel).read_text())
        fns = {
            n.name
            for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        assert fns & {"run_ingestion", "main", "run"}, rel

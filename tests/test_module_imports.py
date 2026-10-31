"""Import smoke for OLAP/OLTP entrypoints (no network / no DB)."""

import importlib
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
DI = SRC / "olap" / "data_ingestion"

OLAP_MODULES = [
    "ingest_buffer",
    "ingest_cdb",
    "ingest_linkedin",
    "ingest_substack",
    "ingest_zernio",
    "ingest_nager",
    "ingest_reddit",
    "ingest_meetup",
    "ingest_eurostat",
    "ingest_wordpress_md",
    "ingest_yahoo_finance_md",
    "ingest_notion_md",
    "ingest_manual",
    "schema_sync",
]

OLTP_MODULES = [
    "ingest_wordpress",
    "ingest_yahoo_finance",
    "ingest_eurostat_fx",
    "ingest_notion",
    "ingest_notion_manual",
]


@pytest.mark.parametrize("name", OLAP_MODULES)
def test_import_olap_module(name):
    path = DI / f"{name}.py"
    assert path.is_file()
    if name == "schema_sync":
        importlib.import_module("src.olap.data_ingestion.schema_sync")


def test_reverse_etl_script_present():
    assert (SRC / "olap" / "reverse_etl.py").is_file()


def test_dbt_lives_under_olap():
    assert (SRC / "olap" / "dbt" / "dbt_project.yml").is_file()
    assert (SRC / "olap" / "dbt" / "profiles.yml").is_file()


@pytest.mark.parametrize("name", OLTP_MODULES)
def test_oltp_script_files_present(name):
    assert (SRC / "oltp" / f"{name}.py").is_file()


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


def test_each_oltp_script_has_callable_entry():
    import ast

    for name in OLTP_MODULES:
        tree = ast.parse((SRC / "oltp" / f"{name}.py").read_text())
        fns = {
            n.name
            for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        assert fns & {"run_ingestion", "main", "run"}, name

"""OLAP /run routes — registration + mocked execution."""

from pathlib import Path
from unittest.mock import patch

from src.api.pipeline_runner import INGEST_SOURCES

EXPECTED_SOURCES = {
    "buffer",
    "zernio",
    "linkedin",
    "nager",
    "cdb",
    "reddit",
    "meetup",
    "eurostat",
    "yahoo_finance",
    "manual",
}


def test_ingest_sources_cover_expected():
    assert set(INGEST_SOURCES) == EXPECTED_SOURCES
    assert "cdp" not in INGEST_SOURCES


def test_ingest_source_scripts_exist():
    src = Path(__file__).resolve().parents[1] / "src"
    for name, meta in INGEST_SOURCES.items():
        script = src / meta["script"]
        assert script.is_file(), f"{name} missing script {script}"
        assert "data_ingestion" in meta["script"], name


def test_list_ingest_sources(client, auth_headers):
    response = client.get("/run/ingest/sources", headers=auth_headers)
    assert response.status_code == 200
    payload = response.json()
    ids = {item["source"] for item in payload["sources"]}
    assert EXPECTED_SOURCES.issubset(ids)
    assert "cdp" not in ids
    assert "reverse_etl" not in ids


def test_unknown_ingest_source_404(client, auth_headers):
    response = client.post(
        "/run/ingest",
        headers=auth_headers,
        json={"source": "does_not_exist"},
    )
    assert response.status_code == 404


def test_post_ingest_invokes_runner(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "buffer",
        "duration_seconds": 0.01,
        "stdout": "ok",
        "stderr": "",
    }
    with patch("src.api.routes.olap.run_ingest", return_value=fake) as mocked:
        response = client.post(
            "/run/ingest",
            headers=auth_headers,
            json={"source": "buffer", "table": "posts", "options": {"lookback": 7}},
        )
    assert response.status_code == 200
    assert response.json()["pipeline"] == "buffer"
    mocked.assert_called_once_with(
        "buffer",
        table="posts",
        options={"lookback": 7},
    )


def test_old_ingest_aliases_gone(client, auth_headers):
    for path in (
        "/run/ingest_buffer",
        "/run/ingest_cdb",
        "/run/ingest/ingest_cdb",
        "/run/pipelines",
        "/run/dbt_build",
        "/run/dbt_transform",
        "/run/reverse_etl",
        "/run/export",
    ):
        if path == "/run/pipelines":
            response = client.get(path, headers=auth_headers)
        else:
            response = client.post(path, headers=auth_headers)
        assert response.status_code == 404, path


def test_offload_route(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "offload",
        "duration_seconds": 0.01,
        "prefix": "raw/olap-offload/20260315T120000Z/",
        "format": "parquet",
        "objects": [
            {
                "table": "t_jager.public_holidays",
                "key": "raw/olap-offload/20260315T120000Z/t_jager__public_holidays.parquet",
                "rows": 2,
                "bytes": 100,
                "format": "parquet",
            }
        ],
        "manifest_key": "raw/olap-offload/20260315T120000Z/manifest.json",
    }
    with patch("src.api.routes.olap.run_offload", return_value=fake) as mocked:
        response = client.post(
            "/run/offload",
            headers=auth_headers,
            json={"tables": ["public_holidays"], "format": "parquet"},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["pipeline"] == "offload"
    assert body["prefix"].startswith("raw/olap-offload/")
    mocked.assert_called_once_with(tables=["public_holidays"], fmt="parquet")


def test_offload_route_requires_auth(client, api_key):
    response = client.post("/run/offload", json={})
    assert response.status_code == 401


def test_transform_route(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "transform",
        "duration_seconds": 0.01,
        "stdout": "",
        "stderr": "",
    }
    with patch("src.api.routes.olap.run_transform", return_value=fake) as mocked:
        response = client.post("/run/transform", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["pipeline"] == "transform"
    mocked.assert_called_once()


def test_mcp_gone(client):
    response = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "ping"})
    assert response.status_code == 404

"""OLAP /run routes — registration + mocked execution."""

from pathlib import Path
from unittest.mock import patch

from src.api.pipeline_runner import OLAP_PIPELINES

EXPECTED_OLAP = {
    "ingest_buffer",
    "ingest_zernio",
    "ingest_linkedin",
    "ingest_substack",
    "ingest_nager",
    "ingest_cdb",
    "ingest_cdp",
    "ingest_reddit",
    "ingest_meetup",
    "ingest_eurostat",
    "ingest_wordpress_md",
    "ingest_yahoo_finance_md",
    "ingest_notion_md",
    "ingest_manual",
    "reverse_etl",
}


def test_olap_pipeline_map_covers_expected():
    assert EXPECTED_OLAP.issubset(set(OLAP_PIPELINES))


def test_olap_pipeline_scripts_exist():
    src = Path(__file__).resolve().parents[1] / "src"
    for name, cmd in OLAP_PIPELINES.items():
        # cmd like ["python", "olap/data_ingestion/ingest_buffer.py"]
        script = src / cmd[1]
        assert script.is_file(), f"{name} missing script {script}"
        if name != "reverse_etl":
            assert "data_ingestion" in cmd[1], name

def test_list_pipelines_includes_new_sources(client, auth_headers):
    response = client.get("/run/pipelines", headers=auth_headers)
    assert response.status_code == 200
    olap = set(response.json()["olap"])
    for name in (
        "ingest_reddit",
        "ingest_meetup",
        "ingest_eurostat",
        "ingest_notion_md",
        "ingest_manual",
    ):
        assert name in olap


def test_unknown_pipeline_404(client, auth_headers):
    response = client.post("/run/ingest/does_not_exist", headers=auth_headers)
    assert response.status_code == 404


def test_ingest_alias_invokes_runner(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "ingest_buffer",
        "duration_seconds": 0.01,
        "stdout": "ok",
        "stderr": "",
    }
    with patch(
        "src.api.routes.olap.run_olap_pipeline", return_value=fake
    ) as mocked:
        response = client.post("/run/ingest_buffer", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["status"] == "success"
    mocked.assert_called_once_with("ingest_buffer")


def test_generic_ingest_path(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "ingest_cdb",
        "duration_seconds": 0.01,
        "stdout": "",
        "stderr": "",
    }
    with patch(
        "src.api.routes.olap.run_olap_pipeline", return_value=fake
    ) as mocked:
        response = client.post("/run/ingest/ingest_cdb", headers=auth_headers)
    assert response.status_code == 200
    mocked.assert_called_once_with("ingest_cdb")


def test_dbt_transform_alias(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "dbt_build",
        "duration_seconds": 0.01,
        "stdout": "",
        "stderr": "",
    }
    with patch("src.api.routes.olap.run_dbt_build", return_value=fake) as mocked:
        response = client.post("/run/dbt_transform", headers=auth_headers)
    assert response.status_code == 200
    mocked.assert_called_once()

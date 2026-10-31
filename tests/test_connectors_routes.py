"""Connector /run/connectors routes."""

from pathlib import Path
from unittest.mock import patch

CONNECTOR_SCRIPTS = {
    "ingest_notion_manual": "ai/connectors/ingest_notion_manual.py",
    "ingest_notion": "ai/connectors/ingest_notion.py",
    "ingest_notion_vectordb": "ai/connectors/ingest_notion_vectordb.py",
    "ingest_substack": "ai/connectors/ingest_substack.py",
}


def test_connector_scripts_exist():
    src = Path(__file__).resolve().parents[1] / "src"
    for rel in CONNECTOR_SCRIPTS.values():
        assert (src / rel).is_file(), rel


def test_removed_oltp_scripts_gone():
    src = Path(__file__).resolve().parents[1] / "src" / "oltp"
    for name in ("ingest_wordpress.py", "ingest_yahoo_finance.py", "ingest_eurostat_fx.py"):
        assert not (src / name).exists(), name


def test_connector_routes_require_auth(client, api_key):
    for name in CONNECTOR_SCRIPTS:
        response = client.post(f"/run/connectors/{name}")
        assert response.status_code == 401, name


def test_removed_oltp_routes_404(client, auth_headers):
    for name in ("ingest_wordpress", "ingest_yahoo_finance", "ingest_eurostat_fx"):
        response = client.post(f"/run/oltp/{name}", headers=auth_headers)
        assert response.status_code == 404, name


def test_legacy_oltp_prefix_404(client, auth_headers):
    response = client.post("/run/oltp/ingest_notion", headers=auth_headers)
    assert response.status_code == 404


def test_connectors_notion_manual_invokes_runner(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "connectors_ingest_notion_manual",
        "duration_seconds": 0.01,
        "stdout": "ok",
        "stderr": "",
    }
    with patch(
        "src.api.routes.connectors.run_pipeline_command", return_value=fake
    ) as mocked:
        response = client.post(
            "/run/connectors/ingest_notion_manual", headers=auth_headers
        )
    assert response.status_code == 200
    mocked.assert_called_once()


def test_connectors_notion_passes_query_args(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "connectors_ingest_notion",
        "duration_seconds": 0.01,
        "stdout": "",
        "stderr": "",
    }
    with patch(
        "src.api.routes.connectors.run_pipeline_command", return_value=fake
    ) as mocked:
        response = client.post(
            "/run/connectors/ingest_notion",
            headers=auth_headers,
            params={
                "database_id": "abc123",
                "full_ingestion": True,
                "lookback_days": 14,
            },
        )
    assert response.status_code == 200
    cmd = mocked.call_args.args[0]
    assert cmd[0] == "python"
    assert cmd[1] == "ai/connectors/ingest_notion.py"
    assert "abc123" in cmd
    assert "--full" in cmd
    assert "--lookback-days=14" in cmd


def test_connectors_notion_vectordb_invokes_runner(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "connectors_ingest_notion_vectordb",
        "duration_seconds": 0.01,
        "stdout": "ok",
        "stderr": "",
    }
    with patch(
        "src.api.routes.connectors.run_pipeline_command", return_value=fake
    ) as mocked:
        response = client.post(
            "/run/connectors/ingest_notion_vectordb", headers=auth_headers
        )
    assert response.status_code == 200
    mocked.assert_called_once()
    assert mocked.call_args.args[0] == [
        "python",
        "ai/connectors/ingest_notion_vectordb.py",
    ]


def test_connectors_substack_invokes_runner(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "connectors_ingest_substack",
        "duration_seconds": 0.01,
        "stdout": "ok",
        "stderr": "",
    }
    with patch(
        "src.api.routes.connectors.run_pipeline_command", return_value=fake
    ) as mocked:
        response = client.post(
            "/run/connectors/ingest_substack", headers=auth_headers
        )
    assert response.status_code == 200
    mocked.assert_called_once()
    assert mocked.call_args.args[0] == [
        "python",
        "ai/connectors/ingest_substack.py",
    ]

"""OLTP /run/oltp routes — registration + mocked execution."""

from pathlib import Path
from unittest.mock import patch

OLTP_SCRIPTS = {
    "ingest_wordpress": "oltp/ingest_wordpress.py",
    "ingest_yahoo_finance": "oltp/ingest_yahoo_finance.py",
    "ingest_eurostat_fx": "oltp/ingest_eurostat_fx.py",
    "ingest_notion_manual": "oltp/ingest_notion_manual.py",
    "ingest_notion": "oltp/ingest_notion.py",
}


def test_oltp_scripts_exist():
    src = Path(__file__).resolve().parents[1] / "src"
    for rel in OLTP_SCRIPTS.values():
        assert (src / rel).is_file(), rel


def test_oltp_routes_require_auth(client, api_key):
    for name in OLTP_SCRIPTS:
        response = client.post(f"/run/oltp/{name}")
        assert response.status_code == 401, name


def test_oltp_routes_invoke_runner(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "oltp_test",
        "duration_seconds": 0.01,
        "stdout": "ok",
        "stderr": "",
    }
    with patch(
        "src.api.routes.oltp.run_pipeline_command", return_value=fake
    ) as mocked:
        for name in (
            "ingest_wordpress",
            "ingest_yahoo_finance",
            "ingest_eurostat_fx",
            "ingest_notion_manual",
        ):
            response = client.post(f"/run/oltp/{name}", headers=auth_headers)
            assert response.status_code == 200, name
            assert response.json()["status"] == "success"
    assert mocked.call_count == 4


def test_oltp_notion_passes_query_args(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "oltp_ingest_notion",
        "duration_seconds": 0.01,
        "stdout": "",
        "stderr": "",
    }
    with patch(
        "src.api.routes.oltp.run_pipeline_command", return_value=fake
    ) as mocked:
        response = client.post(
            "/run/oltp/ingest_notion",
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
    assert cmd[1] == "oltp/ingest_notion.py"
    assert "abc123" in cmd
    assert "--full" in cmd
    assert "--lookback-days=14" in cmd

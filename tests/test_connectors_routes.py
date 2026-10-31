"""Connector /run/connectors routes."""

from pathlib import Path
from unittest.mock import patch

CONNECTOR_MODES = {
    "notion_ops": (["python", "-m", "ai.connectors.notion", "ops"], "/run/connectors/notion"),
    "notion_manual": (
        ["python", "-m", "ai.connectors.notion", "manual"],
        "/run/connectors/notion?mode=manual",
    ),
    "notion_vectordb": (
        ["python", "-m", "ai.connectors.notion", "vectordb"],
        "/run/connectors/notion?mode=vectordb",
    ),
    "substack": (["python", "ai/connectors/substack.py"], "/run/connectors/substack"),
}


def test_connector_modules_exist():
    src = Path(__file__).resolve().parents[1] / "src" / "ai" / "connectors"
    assert (src / "notion" / "ops.py").is_file()
    assert (src / "notion" / "manual.py").is_file()
    assert (src / "notion" / "vectordb.py").is_file()
    assert (src / "notion" / "__main__.py").is_file()
    assert (src / "substack.py").is_file()


def test_connector_routes_require_auth(client, api_key):
    for path in (
        "/run/connectors/notion",
        "/run/connectors/notion?mode=manual",
        "/run/connectors/substack",
        "/run/connectors/ingest_notion",
    ):
        response = client.post(path)
        assert response.status_code == 401, path


def test_legacy_oltp_prefix_404(client, auth_headers):
    response = client.post("/run/oltp/ingest_notion", headers=auth_headers)
    assert response.status_code == 404


def test_connectors_notion_ops_passes_query_args(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "connectors_notion_ops",
        "duration_seconds": 0.01,
        "stdout": "",
        "stderr": "",
    }
    with patch(
        "src.api.routes.connectors.run_pipeline_command", return_value=fake
    ) as mocked:
        response = client.post(
            "/run/connectors/notion",
            headers=auth_headers,
            params={
                "mode": "ops",
                "database_id": "abc123",
                "full_ingestion": True,
                "lookback_days": 14,
            },
        )
    assert response.status_code == 200
    cmd = mocked.call_args.args[0]
    assert cmd[:4] == ["python", "-m", "ai.connectors.notion", "ops"]
    assert "abc123" in cmd
    assert "--full" in cmd
    assert "--lookback-days=14" in cmd


def test_connectors_notion_manual(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "connectors_notion_manual",
        "duration_seconds": 0.01,
        "stdout": "ok",
        "stderr": "",
    }
    with patch(
        "src.api.routes.connectors.run_pipeline_command", return_value=fake
    ) as mocked:
        response = client.post(
            "/run/connectors/notion",
            headers=auth_headers,
            params={"mode": "manual"},
        )
    assert response.status_code == 200
    assert mocked.call_args.args[0] == [
        "python",
        "-m",
        "ai.connectors.notion",
        "manual",
    ]


def test_connectors_notion_vectordb(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "connectors_notion_vectordb",
        "duration_seconds": 0.01,
        "stdout": "ok",
        "stderr": "",
    }
    with patch(
        "src.api.routes.connectors.run_pipeline_command", return_value=fake
    ) as mocked:
        response = client.post(
            "/run/connectors/notion",
            headers=auth_headers,
            params={"mode": "vectordb"},
        )
    assert response.status_code == 200
    assert mocked.call_args.args[0] == [
        "python",
        "-m",
        "ai.connectors.notion",
        "vectordb",
    ]


def test_connectors_substack(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "connectors_substack",
        "duration_seconds": 0.01,
        "stdout": "ok",
        "stderr": "",
    }
    with patch(
        "src.api.routes.connectors.run_pipeline_command", return_value=fake
    ) as mocked:
        response = client.post("/run/connectors/substack", headers=auth_headers)
    assert response.status_code == 200
    assert mocked.call_args.args[0] == ["python", "ai/connectors/substack.py"]


def test_connectors_notion_unknown_mode(client, auth_headers):
    response = client.post(
        "/run/connectors/notion",
        headers=auth_headers,
        params={"mode": "nope"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "error"
    assert "Unknown Notion mode" in body["detail"]


def test_legacy_ingest_substack_alias(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "connectors_substack",
        "duration_seconds": 0.01,
        "stdout": "",
        "stderr": "",
    }
    with patch(
        "src.api.routes.connectors.run_pipeline_command", return_value=fake
    ) as mocked:
        response = client.post(
            "/run/connectors/ingest_substack", headers=auth_headers
        )
    assert response.status_code == 200
    assert mocked.call_args.args[0] == ["python", "ai/connectors/substack.py"]


def test_legacy_ingest_notion_vectordb_alias(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "connectors_notion_vectordb",
        "duration_seconds": 0.01,
        "stdout": "",
        "stderr": "",
    }
    with patch(
        "src.api.routes.connectors.run_pipeline_command", return_value=fake
    ) as mocked:
        response = client.post(
            "/run/connectors/ingest_notion_vectordb", headers=auth_headers
        )
    assert response.status_code == 200
    assert mocked.call_args.args[0] == [
        "python",
        "-m",
        "ai.connectors.notion",
        "vectordb",
    ]


def test_legacy_ingest_notion_alias(client, auth_headers):
    fake = {
        "status": "success",
        "pipeline": "connectors_notion_ops",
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
            params={"database_id": "xyz"},
        )
    assert response.status_code == 200
    assert "xyz" in mocked.call_args.args[0]

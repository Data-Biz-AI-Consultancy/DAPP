from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_healthz():
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_memory_requires_api_key(monkeypatch):
    monkeypatch.setenv("DAPP_API_KEY", "test-key")
    response = client.post("/memory/embed")
    assert response.status_code == 401


def test_list_pipelines(monkeypatch):
    monkeypatch.setenv("DAPP_API_KEY", "test-key")
    response = client.get("/run/pipelines", headers={"X-API-Key": "test-key"})
    assert response.status_code == 200
    body = response.json()
    assert "ingest_cdb" in body["olap"]
    assert "dbt_build" in body["transforms"]

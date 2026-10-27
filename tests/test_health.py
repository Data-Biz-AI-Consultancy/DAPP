from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_healthz():
    response = client.get("/healthz")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "dapp"


def test_readyz_without_database_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"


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


def test_production_rejects_weak_api_key(monkeypatch):
    monkeypatch.setenv("DAPP_ENV", "production")
    monkeypatch.setenv("DAPP_API_KEY", "change-me-local-only")
    response = client.post("/memory/embed", headers={"X-API-Key": "change-me-local-only"})
    assert response.status_code == 500

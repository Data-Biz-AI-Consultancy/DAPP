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

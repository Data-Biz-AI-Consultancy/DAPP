"""X-API-Key auth contract."""

from src.api.auth import _WEAK_KEYS


def test_missing_api_key_config(client, monkeypatch):
    monkeypatch.delenv("DAPP_API_KEY", raising=False)
    response = client.get("/run/pipelines")
    assert response.status_code == 500
    assert "not configured" in response.json()["detail"]


def test_wrong_api_key(client, api_key):
    response = client.get("/run/pipelines", headers={"X-API-Key": "wrong"})
    assert response.status_code == 401


def test_valid_api_key(client, auth_headers):
    response = client.get("/run/pipelines", headers=auth_headers)
    assert response.status_code == 200


def test_bearer_api_key(client, api_key):
    response = client.get(
        "/run/pipelines",
        headers={"Authorization": f"Bearer {api_key}"},
    )
    assert response.status_code == 200


def test_bearer_and_header_either_may_match(client, api_key):
    response = client.get(
        "/run/pipelines",
        headers={"X-API-Key": "wrong", "Authorization": f"Bearer {api_key}"},
    )
    assert response.status_code == 200


def test_production_rejects_each_weak_key(client, monkeypatch):
    monkeypatch.setenv("DAPP_ENV", "production")
    for weak in _WEAK_KEYS:
        if not weak:
            continue
        monkeypatch.setenv("DAPP_API_KEY", weak)
        response = client.get("/run/pipelines", headers={"X-API-Key": weak})
        assert response.status_code == 500, weak
        assert "unsafe" in response.json()["detail"]

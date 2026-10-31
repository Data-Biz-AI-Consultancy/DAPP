"""Liveness / readiness."""

from unittest.mock import MagicMock, patch


def test_healthz(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "dapp"


def test_readyz_without_database_url(client, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"


def test_readyz_with_mock_db(client, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://dapp:dapp@localhost/dapp")

    conn = MagicMock()
    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value = conn
    engine.connect.return_value.__exit__.return_value = False

    with patch("sqlalchemy.create_engine", return_value=engine):
        response = client.get("/readyz")

    assert response.status_code == 200
    assert response.json()["database"] == "up"
    conn.execute.assert_called_once()

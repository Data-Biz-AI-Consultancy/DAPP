from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)

ML_ROUTES = (
    "/predict",
    "/evaluate",
    "/backtest",
    "/linkedin-timeslot/train-validate",
    "/linkedin-timeslot/predict",
)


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


def test_ml_routes_require_api_key(monkeypatch):
    monkeypatch.setenv("DAPP_API_KEY", "test-key")
    for path in ML_ROUTES:
        response = client.post(path)
        assert response.status_code == 401, path


def test_ml_routes_mounted():
    paths = {route.path for route in app.routes if hasattr(route, "path")}
    for path in ML_ROUTES:
        assert path in paths, f"missing ML route {path}"


def test_ml_package_imports():
    """Smoke-import ML modules without training or MotherDuck."""
    from src.ml import backtest, predict, train, utils
    from src.ml.linkedin_publishing_timeslot import nlp_features, predict_pipeline, train_pipeline

    assert callable(train.train_model)
    assert callable(predict.generate_predictions)
    assert callable(backtest.run_backtest)
    assert callable(utils.get_motherduck_connection)
    assert callable(nlp_features.extract_text_features)
    assert callable(train_pipeline.train_and_validate)
    assert callable(predict_pipeline.generate_predictions)

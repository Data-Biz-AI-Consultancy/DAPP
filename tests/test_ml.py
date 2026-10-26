"""ML route/import tests — require full ML deps (installed in CI via requirements.txt)."""

import importlib

import pytest

pytest.importorskip("sqlalchemy")
pytest.importorskip("numpy")
pytest.importorskip("sklearn")
pytest.importorskip("vaderSentiment")

# Import ML first, then reload API app so the soft ML mount succeeds.
importlib.import_module("src.ml.main")
api_main = importlib.import_module("src.api.main")
api_main = importlib.reload(api_main)

from fastapi.testclient import TestClient

app = api_main.app
client = TestClient(app)

ML_ROUTES = (
    "/predict",
    "/evaluate",
    "/backtest",
    "/linkedin-timeslot/train-validate",
    "/linkedin-timeslot/predict",
)


def test_ml_routes_mounted():
    paths = {route.path for route in app.routes if hasattr(route, "path")}
    for path in ML_ROUTES:
        assert path in paths, f"missing ML route {path}"


def test_ml_routes_require_api_key(monkeypatch):
    monkeypatch.setenv("DAPP_API_KEY", "test-key")
    for path in ML_ROUTES:
        response = client.post(path)
        assert response.status_code == 401, path


def test_ml_package_imports():
    """Smoke-import ML modules without training or MotherDuck."""
    from src.ml import backtest, predict, train, utils
    from src.ml.linkedin_publishing_timeslot import (
        nlp_features,
        predict_pipeline,
        train_pipeline,
    )

    assert callable(train.train_model)
    assert callable(predict.generate_predictions)
    assert callable(backtest.run_backtest)
    assert callable(utils.get_motherduck_connection)
    assert callable(nlp_features.extract_text_features)
    assert callable(train_pipeline.train_and_validate)
    assert callable(predict_pipeline.generate_predictions)

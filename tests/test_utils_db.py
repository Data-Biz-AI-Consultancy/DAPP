"""src.utils.db_clients helpers."""

import logging
from unittest.mock import MagicMock, patch

import pytest

from src.utils import db_clients as db


def test_setup_logging():
    logger = db.setup_logging("dapp-test-logger")
    assert isinstance(logger, logging.Logger)
    assert logger.name == "dapp-test-logger"


def test_get_http_headers():
    headers = db.get_http_headers()
    assert "User-Agent" in headers
    assert "DAPP" in headers["User-Agent"]


def test_get_source_db_engine_prefers_source_url(monkeypatch):
    monkeypatch.setenv("SOURCE_DATABASE_URL", "postgresql://src/db")
    monkeypatch.setenv("DATABASE_URL", "postgresql://vector/db")
    with patch("src.utils.db_clients.create_engine") as mocked:
        db.get_source_db_engine()
    mocked.assert_called_once_with("postgresql://src/db")


def test_get_source_db_engine_requires_source_url(monkeypatch):
    monkeypatch.delenv("SOURCE_DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://vector/db")
    with pytest.raises(RuntimeError, match="SOURCE_DATABASE_URL"):
        db.get_source_db_engine()


def test_create_source_postgres_pipeline_requires_source_url(monkeypatch):
    monkeypatch.delenv("SOURCE_DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://vector/db")
    with pytest.raises(RuntimeError, match="SOURCE_DATABASE_URL"):
        db.create_source_postgres_pipeline("p", "ds")


def test_get_db_engine_alias(monkeypatch):
    monkeypatch.setenv("SOURCE_DATABASE_URL", "postgresql://ops/db")
    with patch("src.utils.db_clients.create_engine") as mocked:
        db.get_db_engine()
    mocked.assert_called_once_with("postgresql://ops/db")


def test_get_vector_db_engine_ignores_source(monkeypatch):
    monkeypatch.setenv("SOURCE_DATABASE_URL", "postgresql://ops/db")
    monkeypatch.setenv("DATABASE_URL", "postgresql://vector/db")
    with patch("src.utils.db_clients.create_engine") as mocked:
        db.get_vector_db_engine()
    mocked.assert_called_once_with("postgresql://vector/db")


def test_get_vector_db_engine_prefers_vector_url(monkeypatch):
    monkeypatch.setenv("VECTOR_DATABASE_URL", "postgresql://dedicated/vector")
    monkeypatch.setenv("DATABASE_URL", "postgresql://generic/db")
    with patch("src.utils.db_clients.create_engine") as mocked:
        db.get_vector_db_engine()
    mocked.assert_called_once_with("postgresql://dedicated/vector")


def test_create_motherduck_pipeline_requires_token(monkeypatch):
    monkeypatch.delenv("MOTHERDUCK_TOKEN", raising=False)
    with pytest.raises(SystemExit):
        db.create_motherduck_pipeline("p", "ds")


def test_create_motherduck_pipeline_ok(monkeypatch):
    monkeypatch.setenv("MOTHERDUCK_TOKEN", "tok")
    monkeypatch.setenv("MOTHERDUCK_DATABASE", "staging")
    with patch("dlt.pipeline") as mocked_pipeline:
        with patch("dlt.destinations.motherduck", return_value=MagicMock()):
            db.create_motherduck_pipeline("p", "ds")
    mocked_pipeline.assert_called_once()
    assert mocked_pipeline.call_args.kwargs["dataset_name"] == "ds"


def test_create_source_postgres_pipeline(monkeypatch):
    monkeypatch.setenv("SOURCE_DATABASE_URL", "postgresql://ops/db")
    with patch("dlt.pipeline") as mocked_pipeline:
        with patch("dlt.destinations.postgres", return_value=MagicMock()):
            db.create_source_postgres_pipeline("p", "ds")
    mocked_pipeline.assert_called_once()


def test_utils_package_reexports():
    from src import utils

    assert callable(utils.get_source_db_engine)
    assert callable(utils.get_vector_db_engine)
    assert callable(utils.create_motherduck_pipeline)
    assert callable(utils.create_source_postgres_pipeline)

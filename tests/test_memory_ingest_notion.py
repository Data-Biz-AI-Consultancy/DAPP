"""Notion → memory-staging connector is retired."""

import pytest

from src.ai.connectors.notion.vectordb import run_ingestion


def test_vectordb_connector_retired():
    with pytest.raises(RuntimeError, match="retired"):
        run_ingestion()

"""Substack → memory-staging connector is retired."""

import pytest

from src.ai.connectors import substack


def test_substack_connector_retired():
    with pytest.raises(RuntimeError, match="retired"):
        substack.run_ingestion()

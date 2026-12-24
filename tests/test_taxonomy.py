"""Closed CoALA taxonomy and free-form category helpers."""

from __future__ import annotations

import pytest

from src.ai.memory.errors import UnknownTaxonomyError
from src.ai.memory.taxonomy import (
    MEMORY_TAXONOMY,
    normalize_category,
    normalize_taxonomy,
)


def test_memory_taxonomy_is_coala_set():
    assert MEMORY_TAXONOMY == ("episodic", "semantic", "procedural", "sensory")


@pytest.mark.parametrize("label", MEMORY_TAXONOMY)
def test_normalize_taxonomy_accepts_canonical_labels(label):
    assert normalize_taxonomy(label) == label
    assert normalize_taxonomy(label.upper()) == label
    assert normalize_taxonomy(f"  {label.title()}  ") == label


def test_normalize_taxonomy_optional_omission():
    assert normalize_taxonomy(None) is None
    assert normalize_taxonomy("  ") is None


def test_normalize_taxonomy_required_missing():
    with pytest.raises(UnknownTaxonomyError, match="taxonomy is required"):
        normalize_taxonomy(None, required=True)
    with pytest.raises(UnknownTaxonomyError, match="taxonomy is required"):
        normalize_taxonomy(" ", required=True)


def test_normalize_taxonomy_rejects_retired_and_unknown_labels():
    for label in ("fact", "event", "sales"):
        with pytest.raises(UnknownTaxonomyError, match="Allowed:"):
            normalize_taxonomy(label)


def test_normalize_category_is_freeform():
    assert normalize_category(None) is None
    assert normalize_category("  ") is None
    assert normalize_category("  Sales  ") == "Sales"
    assert normalize_category("fact") == "fact"
    assert len(normalize_category("x" * 300) or "") == 255

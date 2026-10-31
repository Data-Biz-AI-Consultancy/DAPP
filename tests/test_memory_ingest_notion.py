"""Unit tests for Notion → VectorDB m_staging (no DB)."""

from src.ai.connectors.ingest_notion_vectordb import (
    _content_hash,
    pages_to_staging_rows,
)


def test_content_hash_stable():
    a = _content_hash("p1", "hello", "2024-01-01")
    b = _content_hash("p1", "hello", "2024-01-01")
    c = _content_hash("p1", "hello!", "2024-01-01")
    assert a == b
    assert a != c
    assert len(a) == 64


def test_pages_to_staging_rows():
    rows = pages_to_staging_rows(
        [
            {
                "id": "abc",
                "database_id": "db1",
                "title": "Hello",
                "content": "  body  ",
                "created_time": None,
                "last_edited_time": "2024-01-02T00:00:00Z",
            }
        ]
    )
    assert len(rows) == 1
    assert rows[0]["id"] == "abc"
    assert rows[0]["cleaned_content"] == "body"
    assert rows[0]["content_hash"]

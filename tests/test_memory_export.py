"""GET /memory/export — streaming memory dump."""

from __future__ import annotations

import json
from unittest.mock import patch

import pytest

from src.ai.memory.errors import ExportFormatError, UnknownExportTableError
from src.ai.memory.export import (
    iter_memory_export,
    normalize_export_tables,
    parse_tables_param,
    validate_export_request,
)


def test_memory_export_requires_auth(client, api_key):
    response = client.get("/memory/export")
    assert response.status_code == 401


def test_memory_export_jsonl_streams(client, auth_headers):
    lines = [
        json.dumps(
            {
                "table": "memories",
                "row": {
                    "id": "e1",
                    "content": "hello",
                    "metadata": {"id": "h1"},
                    "embedding": [0.1, 0.2],
                },
            }
        )
        + "\n",
    ]

    with patch(
        "src.api.routes.memory.iter_memory_export",
        return_value=iter(lines),
    ) as mocked:
        response = client.get("/memory/export", headers=auth_headers)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/x-ndjson")
    assert "memory-export.jsonl" in response.headers.get("content-disposition", "")
    body_lines = [ln for ln in response.text.splitlines() if ln.strip()]
    assert len(body_lines) == 1
    assert json.loads(body_lines[0])["table"] == "memories"
    assert json.loads(body_lines[0])["row"]["embedding"] == [0.1, 0.2]
    mocked.assert_called_once()
    args, _kwargs = mocked.call_args
    assert args[0] == ["memories"]
    assert args[1] == "jsonl"


def test_memory_export_tables_and_csv(client, auth_headers):
    lines = ["id,content\n", "1,hello\n"]
    with patch(
        "src.api.routes.memory.iter_memory_export",
        return_value=iter(lines),
    ) as mocked:
        response = client.get(
            "/memory/export",
            headers=auth_headers,
            params={"format": "csv", "tables": "memories"},
        )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "memory-export.csv" in response.headers.get("content-disposition", "")
    assert "hello" in response.text
    mocked.assert_called_once_with(["memories"], "csv")


def test_memory_export_legacy_aliases_map_to_memories(client, auth_headers):
    with patch(
        "src.api.routes.memory.iter_memory_export",
        return_value=iter([]),
    ) as mocked:
        response = client.get(
            "/memory/export",
            headers=auth_headers,
            params={"tables": "staging,embeddings"},
        )
    assert response.status_code == 200
    mocked.assert_called_once_with(["memories"], "jsonl")


def test_memory_export_unknown_table(client, auth_headers):
    response = client.get(
        "/memory/export",
        headers=auth_headers,
        params={"tables": "facts,soul"},
    )
    assert response.status_code == 400
    assert "soul" in response.json()["detail"]


def test_memory_export_bad_format(client, auth_headers):
    response = client.get(
        "/memory/export",
        headers=auth_headers,
        params={"format": "parquet"},
    )
    assert response.status_code == 400


def test_parse_and_normalize_tables():
    assert parse_tables_param(None) == ["memories"]
    assert parse_tables_param("staging, embeddings, staging") == ["memories"]
    assert normalize_export_tables(["embeddings"]) == ["memories"]
    with pytest.raises(UnknownExportTableError):
        normalize_export_tables(["nope"])
    with pytest.raises(UnknownExportTableError):
        normalize_export_tables(["facts"])


def test_validate_export_request_csv_rules():
    assert validate_export_request(["memories"], "csv") == (
        ["memories"],
        "csv",
    )
    with pytest.raises(ExportFormatError):
        validate_export_request(["memories"], "xml")


def test_iter_memory_export_jsonl_from_memory_store():
    from src.ai.memory.lake_store import clear_memory_store_cache, get_memory_store

    clear_memory_store_cache()
    store = get_memory_store()
    store.put_staging(
        {
            "id": "e1",
            "content_hash": "e1",
            "content": "hi",
            "ingested_by": "tester",
            "ingested_by_name": "Tester",
            "metadata": {"id": "h1"},
        }
    )
    store.put_embedding(
        "agent_memories",
        {
            "id": "e1",
            "content": "hi",
            "metadata": {"id": "h1"},
            "embedding": [0.1, 0.2],
        },
    )
    chunks = list(iter_memory_export(tables=["memories"], fmt="jsonl"))
    assert len(chunks) == 1
    payload = json.loads(chunks[0])
    assert payload["table"] == "memories"
    assert payload["row"]["embedding"] == [0.1, 0.2]
    clear_memory_store_cache()


def test_iter_memory_export_csv_from_memory_store():
    from src.ai.memory.lake_store import clear_memory_store_cache, get_memory_store

    clear_memory_store_cache()
    store = get_memory_store()
    store.put_staging(
        {
            "id": "e1",
            "content_hash": "e1",
            "content": "hello csv",
            "ingested_by": "tester",
            "ingested_by_name": "Tester",
        }
    )
    chunks = list(iter_memory_export(tables=["memories"], fmt="csv"))
    body = "".join(chunks)
    assert "hello csv" in body
    assert "content" in body
    clear_memory_store_cache()

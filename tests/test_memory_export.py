"""GET /memory/export — streaming memory dump."""

from __future__ import annotations

import json
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest

from src.ai.memory.errors import ExportFormatError, UnknownExportTableError
from src.ai.memory.export import (
    iter_memory_export,
    normalize_export_tables,
    parse_tables_param,
    validate_export_request,
    _serialize_row,
    _vector_to_floats,
)


def test_memory_export_requires_auth(client, api_key):
    response = client.get("/memory/export")
    assert response.status_code == 401


def test_memory_export_jsonl_streams(client, auth_headers):
    lines = [
        json.dumps(
            {
                "table": "facts",
                "row": {
                    "id": 1,
                    "entity_name": "Acme",
                    "entity_type": "org",
                    "fact_details": "pays invoice",
                    "source_table": "agent_memories",
                    "source_id": "h1",
                    "confidence": 0.9,
                    "created_at": "2026-01-01T00:00:00+00:00",
                    "updated_at": "2026-01-01T00:00:00+00:00",
                },
            }
        )
        + "\n",
        json.dumps(
            {
                "table": "embeddings",
                "row": {
                    "id": "e1",
                    "content": "hello",
                    "metadata": {"id": "h1"},
                    "embedding": [0.1, 0.2],
                    "source_id": "h1",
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
    assert len(body_lines) == 2
    assert json.loads(body_lines[0])["table"] == "facts"
    assert json.loads(body_lines[1])["row"]["embedding"] == [0.1, 0.2]
    mocked.assert_called_once()
    args, _kwargs = mocked.call_args
    assert args[0] == ["facts", "events", "staging", "embeddings"]
    assert args[1] == "jsonl"


def test_memory_export_tables_and_csv(client, auth_headers):
    lines = ["# table=facts\n", "id,entity_name\n", "1,Acme\n"]
    with patch(
        "src.api.routes.memory.iter_memory_export",
        return_value=iter(lines),
    ) as mocked:
        response = client.get(
            "/memory/export",
            headers=auth_headers,
            params={"format": "csv", "tables": "facts,events"},
        )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "memory-export.csv" in response.headers.get("content-disposition", "")
    assert response.text.startswith("# table=facts")
    mocked.assert_called_once_with(["facts", "events"], "csv")


def test_memory_export_csv_rejects_embeddings(client, auth_headers):
    response = client.get(
        "/memory/export",
        headers=auth_headers,
        params={"format": "csv", "tables": "facts,embeddings"},
    )
    assert response.status_code == 400
    assert "csv" in response.json()["detail"].lower()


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
    assert parse_tables_param(None) == [
        "facts",
        "events",
        "staging",
        "embeddings",
    ]
    assert parse_tables_param("facts, events, facts") == ["facts", "events"]
    assert normalize_export_tables(["embeddings"]) == ["embeddings"]
    with pytest.raises(UnknownExportTableError):
        normalize_export_tables(["nope"])


def test_validate_export_request_csv_rules():
    assert validate_export_request(["facts", "events"], "csv") == (
        ["facts", "events"],
        "csv",
    )
    with pytest.raises(ExportFormatError):
        validate_export_request(["staging"], "csv")
    with pytest.raises(ExportFormatError):
        validate_export_request(["facts"], "xml")


def test_vector_to_floats_and_serialize_row():
    assert _vector_to_floats(None) is None
    assert _vector_to_floats("[0.1, 0.2, 0.3]") == [0.1, 0.2, 0.3]
    assert _vector_to_floats([1, 2]) == [1.0, 2.0]
    row = _serialize_row(
        "embeddings",
        {
            "id": "e1",
            "content": "hi",
            "metadata": {"k": "v"},
            "embedding": "[0.5,0.25]",
            "source_id": "s1",
        },
    )
    assert row["embedding"] == [0.5, 0.25]
    fact = _serialize_row(
        "facts",
        {"id": 1, "confidence": Decimal("0.75"), "created_at": None},
    )
    assert fact["confidence"] == 0.75


def test_iter_memory_export_jsonl_from_mock_db():
    fact_row = {
        "id": 1,
        "entity_name": "Acme",
        "entity_type": "org",
        "fact_details": "note",
        "source_table": "agent_memories",
        "source_id": "h1",
        "confidence": Decimal("1"),
        "created_at": None,
        "updated_at": None,
    }
    emb_row = {
        "id": "e1",
        "content": "hi",
        "metadata": {"id": "h1"},
        "embedding": "[0.1,0.2]",
        "source_id": "h1",
    }

    fact_result = MagicMock()
    fact_result.mappings.return_value = iter([fact_row])
    emb_result = MagicMock()
    emb_result.mappings.return_value = iter([emb_row])

    conn = MagicMock()
    conn.execution_options.return_value.execute.side_effect = [
        fact_result,
        emb_result,
    ]

    stream_cm = MagicMock()
    stream_cm.__enter__.return_value = conn
    stream_cm.__exit__.return_value = False

    engine = MagicMock()
    engine.connect.return_value.execution_options.return_value = stream_cm

    with patch("src.ai.memory.export.get_vector_db_engine", return_value=engine):
        chunks = list(
            iter_memory_export(tables=["facts", "embeddings"], fmt="jsonl")
        )

    assert len(chunks) == 2
    first = json.loads(chunks[0])
    second = json.loads(chunks[1])
    assert first["table"] == "facts"
    assert first["row"]["entity_name"] == "Acme"
    assert first["row"]["confidence"] == 1.0
    assert second["table"] == "embeddings"
    assert second["row"]["embedding"] == [0.1, 0.2]
    engine.dispose.assert_called_once()


def test_iter_memory_export_csv_from_mock_db():
    fact_row = {
        "id": 1,
        "entity_name": "Acme",
        "entity_type": "org",
        "fact_details": "note",
        "source_table": "agent_memories",
        "source_id": "h1",
        "confidence": Decimal("1"),
        "created_at": None,
        "updated_at": None,
    }
    event_row = {
        "id": 2,
        "event_name": "sync",
        "event_description": "standup",
        "event_timestamp": None,
        "actors": ["a"],
        "source_table": "agent_memories",
        "source_id": "h2",
        "outcome": "ok",
        "created_at": None,
    }

    fact_result = MagicMock()
    fact_result.mappings.return_value = iter([fact_row])
    event_result = MagicMock()
    event_result.mappings.return_value = iter([event_row])

    conn = MagicMock()
    conn.execution_options.return_value.execute.side_effect = [
        fact_result,
        event_result,
    ]

    stream_cm = MagicMock()
    stream_cm.__enter__.return_value = conn
    stream_cm.__exit__.return_value = False

    engine = MagicMock()
    engine.connect.return_value.execution_options.return_value = stream_cm

    with patch("src.ai.memory.export.get_vector_db_engine", return_value=engine):
        chunks = list(iter_memory_export(tables=["facts", "events"], fmt="csv"))

    body = "".join(chunks)
    assert "# table=facts" in body
    assert "# table=events" in body
    assert "Acme" in body
    assert "sync" in body
    assert "entity_name" in body
    engine.dispose.assert_called_once()

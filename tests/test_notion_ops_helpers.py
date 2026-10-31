"""Pure helpers in Notion ops connector (no Notion API / no DB)."""

from unittest.mock import MagicMock, patch

from src.ai.connectors.notion import ops


def test_format_uuid_inserts_hyphens():
    raw = "b5ad53f72b0e45e3b481e25da2703fd8"
    assert ops.format_uuid(raw) == "b5ad53f7-2b0e-45e3-b481-e25da2703fd8"


def test_format_uuid_passthrough_when_already_formatted():
    formatted = "b5ad53f7-2b0e-45e3-b481-e25da2703fd8"
    assert ops.format_uuid(formatted) == formatted


def test_format_uuid_empty():
    assert ops.format_uuid("") == ""


def test_get_notion_headers_includes_bearer(monkeypatch):
    monkeypatch.setenv("NOTION_API_KEY", "secret-token")
    headers = ops.get_notion_headers()
    assert headers["Authorization"] == "Bearer secret-token"
    assert headers["Notion-Version"] == "2022-06-28"


def test_get_active_databases_falls_back_when_query_fails():
    engine = MagicMock()
    engine.connect.return_value.__enter__.side_effect = RuntimeError("no schema")
    dbs = ops.get_active_databases(engine)
    assert len(dbs) >= 1
    assert "database_id" in dbs[0]


def test_get_active_databases_reads_monitored_rows():
    row = MagicMock()
    row._mapping = {
        "database_id": "abc",
        "name": "Test DB",
        "type": "database",
    }
    conn = MagicMock()
    conn.execute.return_value = [row]
    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value = conn

    dbs = ops.get_active_databases(engine)
    assert dbs == [{"database_id": "abc", "name": "Test DB", "type": "database"}]


def test_parse_page_data_extracts_title_and_todo():
    page = {
        "id": "page-1",
        "properties": {
            "Name": {
                "type": "title",
                "title": [{"plain_text": "Weekly sync"}],
            }
        },
        "parent": {"database_id": "db-uuid-with-dashes"},
        "created_time": "2024-01-01T00:00:00Z",
        "last_edited_time": "2024-01-02T00:00:00Z",
    }
    blocks = [
        {
            "type": "to_do",
            "to_do": {
                "checked": True,
                "rich_text": [{"plain_text": "Ship tests"}],
            },
        }
    ]
    parsed = ops.parse_page_data(page, blocks, "meeting_notes", "2024-01-01T00:00:00Z")
    assert parsed["title"] == "Weekly sync"
    assert parsed["database_id"] == "dbuuidwithdashes"
    assert "[x] Ship tests" in parsed["content"]
    assert "Ship tests" in parsed["action_items"]


def test_notion_cli_ops_dispatches(monkeypatch):
    called = {}

    def fake_run(database_id, full_ingestion=False, lookback_days=7):
        called["args"] = (database_id, full_ingestion, lookback_days)

    with patch.object(ops, "run_ingestion", fake_run):
        from src.ai.connectors.notion.__main__ import main

        main(["ops", "db123", "--full", "--lookback-days", "3"])

    assert called["args"] == ("db123", True, 3)

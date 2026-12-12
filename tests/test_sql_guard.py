"""Read-only SQL guard (sqlglot)."""

import pytest

from src.mcp.sql_guard import SqlGuardError, guarded_sql


def test_allows_schema_qualified_select():
    sql = guarded_sql("SELECT content FROM m_embeddings.notion_pages LIMIT 5")
    assert "m_embeddings" in sql
    assert "LIMIT 100" in sql or "LIMIT 5" in sql
    assert sql.upper().startswith("SELECT")


def test_allows_keyword_inside_string():
    rendered = guarded_sql("SELECT 'DROP TABLE' AS label FROM m_fact.memory_facts")
    assert "DROP TABLE" in rendered


def test_caps_client_limit():
    rendered = guarded_sql("SELECT id FROM m_staging.substack_posts", limit=1000)
    assert "LIMIT 100" in rendered


@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO m_staging.notion_pages (content_hash) VALUES ('a')",
        "UPDATE m_staging.notion_pages SET processed = 1",
        "DELETE FROM m_fact.memory_facts",
        "DROP TABLE m_staging.notion_pages",
        "SELECT * INTO m_staging.out FROM m_staging.notion_pages",
        "COPY m_staging.notion_pages TO STDOUT",
        "SET statement_timeout = 0",
        "SELECT 1; SELECT 2",
        "SELECT id FROM m_embeddings.notion_pages; DROP TABLE m_fact.memory_facts",
        "SELECT * FROM pg_catalog.pg_user",
        "SELECT * FROM information_schema.tables",
        "SELECT pg_read_file('/etc/passwd')",
        "SELECT id FROM m_embeddings.notion_pages FOR UPDATE",
        "SELECT id FROM notion_pages",
        "",
        "   ",
    ],
)
def test_rejects_unsafe_sql(sql):
    with pytest.raises(SqlGuardError):
        guarded_sql(sql)

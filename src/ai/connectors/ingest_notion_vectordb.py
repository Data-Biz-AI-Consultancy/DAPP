"""Stage Notion pages into VectorDB `m_staging` for AI memory (not MotherDuck).

Reads ops Postgres `s_notion.pages` via SOURCE_DATABASE_URL (filled by
`POST /run/connectors/ingest_notion`), then upserts into DAPP VectorDB
`m_staging.notion_pages` via DATABASE_URL / VECTOR_DATABASE_URL.
"""

from __future__ import annotations

import hashlib
import os
import sys
from typing import Any, Dict, Iterable, List, Optional

from sqlalchemy import text

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from utils import get_source_db_engine, get_vector_db_engine, setup_logging

logger = setup_logging("connectors-ingest-notion-vectordb")

UPSERT_STAGING = text(
    """
    INSERT INTO m_staging.notion_pages (
        id, database_id, title, content, cleaned_content,
        category, content_hash, created_time, last_edited_time, processed
    ) VALUES (
        :id, :database_id, :title, :content, :cleaned_content,
        :category, :content_hash, :created_time, :last_edited_time, 0
    )
    ON CONFLICT (content_hash) DO UPDATE SET
        id = EXCLUDED.id,
        database_id = EXCLUDED.database_id,
        title = EXCLUDED.title,
        content = EXCLUDED.content,
        cleaned_content = EXCLUDED.cleaned_content,
        category = EXCLUDED.category,
        created_time = EXCLUDED.created_time,
        last_edited_time = EXCLUDED.last_edited_time,
        processed = 0
    """
)


def _content_hash(page_id: str, content: str, last_edited: Any) -> str:
    raw = f"{page_id}|{last_edited or ''}|{content or ''}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def fetch_ops_notion_pages(limit: Optional[int] = None) -> List[Dict[str, Any]]:
    engine = get_source_db_engine()
    sql = """
        SELECT id, database_id, title, content, url,
               created_time, last_edited_time
        FROM s_notion.pages
        ORDER BY last_edited_time DESC NULLS LAST
    """
    if limit is not None:
        sql += f" LIMIT {int(limit)}"
    with engine.connect() as conn:
        rows = conn.execute(text(sql)).mappings()
        return [dict(r) for r in rows]


def pages_to_staging_rows(pages: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for page in pages:
        page_id = str(page.get("id") or "")
        content = page.get("content") or ""
        title = page.get("title") or ""
        cleaned = content.strip() or title
        out.append(
            {
                "id": page_id,
                "database_id": page.get("database_id"),
                "title": (title or "")[:1024],
                "content": content,
                "cleaned_content": cleaned,
                "category": None,
                "content_hash": _content_hash(
                    page_id, cleaned, page.get("last_edited_time")
                ),
                "created_time": page.get("created_time"),
                "last_edited_time": page.get("last_edited_time"),
            }
        )
    return out


def upsert_staging(rows: List[Dict[str, Any]]) -> int:
    if not rows:
        return 0
    vector = get_vector_db_engine()
    with vector.begin() as conn:
        for row in rows:
            conn.execute(UPSERT_STAGING, row)
    return len(rows)


def run_ingestion(limit: Optional[int] = None) -> Dict[str, int]:
    logger.info("Notion → VectorDB m_staging.notion_pages")
    pages = fetch_ops_notion_pages(limit=limit)
    rows = pages_to_staging_rows(pages)
    written = upsert_staging(rows)
    logger.info("Staged %s notion pages (from %s ops rows)", written, len(pages))
    return {"ops_pages": len(pages), "staged": written}


if __name__ == "__main__":
    run_ingestion()

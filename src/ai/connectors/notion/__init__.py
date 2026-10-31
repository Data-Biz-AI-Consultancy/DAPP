"""Notion connector — ops Postgres landing, manual pages, and VectorDB staging.

Run modes via ``python -m ai.connectors.notion <mode>`` (cwd=``src/``):

* ``ops`` — Notion API → ``s_notion``
* ``manual`` — Notion API → ``s_manual``
* ``vectordb`` — ops ``s_notion.pages`` → VectorDB ``m_staging.notion_pages``
"""

from .manual import run_ingestion as run_manual_ingestion
from .ops import run_ingestion as run_ops_ingestion
from .vectordb import (
    _content_hash,
    pages_to_staging_rows,
    run_ingestion as run_vectordb_ingestion,
)

__all__ = [
    "run_ops_ingestion",
    "run_manual_ingestion",
    "run_vectordb_ingestion",
    "pages_to_staging_rows",
    "_content_hash",
]

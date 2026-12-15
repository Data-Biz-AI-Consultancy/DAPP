"""Notion connector — ops Postgres landing + manual pages.

Run modes via ``python -m ai.connectors.notion <mode>`` (cwd=``src/``):

* ``ops`` — Notion API → ``s_notion``
* ``manual`` — Notion API → ``s_manual``
* ``vectordb`` — **retired** (raises; use ``POST /memory/ingest``)
"""

from .manual import run_ingestion as run_manual_ingestion
from .ops import run_ingestion as run_ops_ingestion
from .vectordb import run_ingestion as run_vectordb_ingestion

__all__ = [
    "run_ops_ingestion",
    "run_manual_ingestion",
    "run_vectordb_ingestion",
]

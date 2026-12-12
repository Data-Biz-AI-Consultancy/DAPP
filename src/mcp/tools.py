"""MCP tool implementations. DB credentials stay in the server process.

Annotations stay evaluated so FastMCP 1.10 can inspect them.
"""

from typing import Any

from fastapi import HTTPException

from src.ai.memory.embed_job import run_embed_job
from src.ai.memory.errors import MemoryStoreError, UnknownSourceError, redact
from src.ai.memory.health import memory_health
from src.ai.memory.search import search_memories
from src.api.pipeline_runner import run_pipeline_command
from src.mcp.sql_guard import SqlGuardError
from src.mcp.vector_sql import execute_guarded_sql, list_memory_tables

_NOTION = ["python", "-m", "ai.connectors.notion", "vectordb"]
_SUBSTACK = ["python", "ai/connectors/substack.py"]
_STDOUT_CAP = 4000


def memory_search(
    query: str,
    sources: list[str] | None = None,
    limit: int = 8,
) -> dict:
    """Semantic search over m_embeddings. Returns id, source, content, metadata, and cosine score."""
    try:
        return search_memories(query, sources, limit)
    except UnknownSourceError as exc:
        raise SqlGuardError(str(exc)) from exc
    except MemoryStoreError as exc:
        raise SqlGuardError(str(exc)) from exc


def memory_embed(limit: int | None = None) -> dict:
    """Embed pending m_staging rows into m_embeddings with the local 768-d model."""
    try:
        return run_embed_job(limit)
    except MemoryStoreError as exc:
        raise SqlGuardError(str(exc)) from exc


def memory_ingest_notion() -> dict:
    """Stage Notion pages into m_staging.notion_pages (vectordb connector)."""
    return _run_connector(_NOTION, "connectors_notion_vectordb")


def memory_ingest_substack() -> dict:
    """Stage Substack posts into m_staging.substack_posts."""
    return _run_connector(_SUBSTACK, "connectors_substack")


def memory_health_tool() -> dict:
    """Check VectorDB readiness (connectivity and the vector extension)."""
    return memory_health()


def vector_sql_query(sql: str, limit: int = 100) -> dict:
    """Run one read-only SELECT on m_staging, m_embeddings, m_fact, or m_episodic."""
    return execute_guarded_sql(sql, limit)


def vector_list_tables() -> dict:
    """List base tables in the m_staging, m_embeddings, m_fact, and m_episodic schemas."""
    return list_memory_tables()


def register(mcp: Any) -> None:
    """Attach the v1 tool surface to a FastMCP server."""
    mcp.tool()(memory_search)
    mcp.tool()(memory_embed)
    mcp.tool()(memory_ingest_notion)
    mcp.tool()(memory_ingest_substack)
    mcp.tool(name="memory_health")(memory_health_tool)
    mcp.tool()(vector_sql_query)
    mcp.tool()(vector_list_tables)


def _run_connector(cmd: list[str], pipeline_name: str) -> dict:
    try:
        payload = run_pipeline_command(cmd, pipeline_name)
    except HTTPException as exc:
        detail = exc.detail
        if not isinstance(detail, str):
            detail = "Connector failed"
        return {"status": "error", "detail": redact(detail)[:_STDOUT_CAP]}
    return {
        "status": payload.get("status", "success"),
        "pipeline": payload.get("pipeline"),
        "duration_seconds": payload.get("duration_seconds"),
        "stdout": _clip(payload.get("stdout") or ""),
        "stderr": _clip(payload.get("stderr") or ""),
    }


def _clip(value: object) -> str:
    text = redact(value)
    if len(text) > _STDOUT_CAP:
        return text[:_STDOUT_CAP] + "...[truncated]"
    return text

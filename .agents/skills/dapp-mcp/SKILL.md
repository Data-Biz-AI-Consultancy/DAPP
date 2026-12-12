---
name: dapp-mcp
description: >-
  Use this skill when working on the DAPP MCP server: streamable HTTP /mcp,
  stdio python -m src.mcp, memory tools, or the guarded VectorDB SQL contract.
---

# DAPP MCP

DAPP hosts the MCP server. Database credentials stay in the DAPP process. Jager and CDB do not get Postgres access.

## Transports

| Transport | How | Auth |
|-----------|-----|------|
| Streamable HTTP | `http://localhost:8002/mcp` (compose host `8002` → container `8000`) | `X-API-Key` and/or `Authorization: Bearer` = `DAPP_API_KEY` |
| stdio | `PYTHONPATH=. python -m src.mcp` from the repo root | None (local process). Still only guarded SQL; do not print `DATABASE_URL`. |

Implementation: [`src/mcp/server.py`](../../../src/mcp/server.py), tools in [`src/mcp/tools.py`](../../../src/mcp/tools.py). FastAPI mounts the streamable app in [`src/api/main.py`](../../../src/api/main.py) and starts the session manager in its lifespan.

## Tools

| Tool | Behavior |
|------|----------|
| `memory_search` | Same search as `POST /memory/search` |
| `memory_embed` | Same job as `POST /memory/embed` |
| `memory_ingest_notion` | Notion → `m_staging.notion_pages` |
| `memory_ingest_substack` | Substack → `m_staging.substack_posts` |
| `memory_health` | VectorDB ping plus the `vector` extension |
| `vector_sql_query` | One read-only `SELECT` / `WITH … SELECT` |
| `vector_list_tables` | Tables in `m_staging`, `m_embeddings`, `m_fact`, `m_episodic` |

`/memory/distill` and `/memory/episodic` are not MCP tools.

## Guarded SQL (`vector_sql_query`)

Code: [`src/mcp/sql_guard.py`](../../../src/mcp/sql_guard.py), execution in [`src/mcp/vector_sql.py`](../../../src/mcp/vector_sql.py).

- One statement, parsed with sqlglot (`postgres`).
- `SELECT` or `WITH … SELECT` only. DDL, DML, `COPY`, `SET`, `SELECT INTO`, and row locks are rejected.
- Tables must be schema-qualified. Allowed schemas: `m_staging`, `m_embeddings`, `m_fact`, `m_episodic`.
- Executed in a read-only transaction with `statement_timeout` 5s.
- Row cap 100. The client `limit` cannot raise that cap.
- The tool never accepts a database URL and responses must not include connection strings.

## Cursor

Streamable HTTP:

```json
{
  "mcpServers": {
    "dapp": {
      "url": "http://localhost:8002/mcp",
      "headers": {
        "Authorization": "Bearer <DAPP_API_KEY>"
      }
    }
  }
}
```

Local stdio (set `DATABASE_URL` to the host-published VectorDB, `localhost:5434`):

```json
{
  "mcpServers": {
    "dapp": {
      "command": "python",
      "args": ["-m", "src.mcp"],
      "cwd": "/path/to/DAPP",
      "env": {
        "PYTHONPATH": ".",
        "DATABASE_URL": "postgresql://dapp:dapp@localhost:5434/dapp"
      }
    }
  }
}
```

This change does not publish `/mcp` through nexus or Caddy. Remote callers use the Pavilion (or other DAPP host) directly.

Related: [dapp-vector-memory](../dapp-vector-memory/SKILL.md), [dapp-api-auth](../dapp-api-auth/SKILL.md).

---
name: dapp-mcp
description: >-
  Historical note: DAPP MCP (streamable HTTP /mcp and stdio python -m src.mcp)
  was removed — memory is HTTP-only via /memory. Do not re-add without an
  explicit product decision.
---

# DAPP MCP — retired

**Status:** `src/mcp/` is **not** in the tree. `/mcp` is not mounted on the FastAPI app. There is no `mcp` dependency.

Memory remains available over authenticated HTTP only:

- `POST /memory/ingest`
- `GET /memory/search`
- `GET /memory/export`

If MCP returns later:

1. Recreate under `src/mcp/` (server, tools, optional guarded SQL).
2. Mount streamable HTTP from [`src/api/main.py`](../../../src/api/main.py) with the same `DAPP_API_KEY` auth as other routes.
3. Restore this skill with transports, tool list, and client snippets.
4. Re-add `mcp` (and any SQL-guard deps) to `requirements.txt` / `pyproject.toml` with exact pins.

Related: [dapp-vector-memory](../dapp-vector-memory/SKILL.md), [dapp-api-auth](../dapp-api-auth/SKILL.md).

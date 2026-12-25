---
name: dapp-mcp
description: >-
  Historical note: DAPP MCP (streamable HTTP /mcp and stdio python -m src.mcp)
  was removed — memory is HTTP-only via /memory. Product docs list MCP as
  planned. Do not re-add /mcp without an explicit implementation change.
---

# DAPP MCP — planned, retired in code

**Product:** MCP is **planned**. Callers today read public `/openapi.json`, then use the authenticated HTTP API. Public docs: [website/docs/mcp.md](../../../website/docs/mcp.md), [website/docs/authentication.md](../../../website/docs/authentication.md), and [website/docs/getting-started.md](../../../website/docs/getting-started.md).

**Code status:** `src/mcp/` is **not** in the tree. `/mcp` is not mounted on the FastAPI app. There is no `mcp` dependency. Do not document `/mcp` as live.

Memory remains available over authenticated HTTP only:

- `POST /memory/ingest`
- `GET /memory/search`
- `GET /memory/export`

If MCP is implemented later:

1. Recreate under `src/mcp/` (server, tools, optional guarded SQL).
2. Mount streamable HTTP from [`src/api/main.py`](../../../src/api/main.py) with the same `DAPP_API_KEY` auth as other routes.
3. Restore this skill with transports, tool list, and client snippets.
4. Re-add `mcp` (and any SQL-guard deps) to `requirements.txt` / `pyproject.toml` with exact pins.
5. Update [README.md](../../../README.md), [AGENTS.md](../../../AGENTS.md), and the Docusaurus docs so shipped vs planned labeling matches the code.

Related: [dapp-vector-memory](../dapp-vector-memory/SKILL.md), [dapp-api-auth](../dapp-api-auth/SKILL.md).

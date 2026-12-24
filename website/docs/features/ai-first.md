---
title: AI first
---

# AI first

Any AI can attach to the private brain. Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Codex, Cursor, ChatGPT, n8n, local agents, and similar callers send `DAPP_API_KEY` and use memories, ontology, plus the lake.

Agents and orchestrators talk to one authenticated HTTP API. They do not receive Postgres, warehouse, or lake credentials.

HTTP is the live attach path today. MCP is planned. Face Knowledge Explorer is the live human window over pgvector memories.

## What you can do today

Give the AI the API key and the local base URL `http://localhost:8000`. It can ingest and search memories, resolve ontology terms, read skills, keep state and soul, and query the lake.

Send `X-API-Key` or `Authorization: Bearer` with `DAPP_API_KEY` on every non-health route.

OpenAPI tags:

| Tag | Paths |
|-----|--------|
| **AI** | `/memory/*`, `/ontology/*`, `/skills/*`, `/state/*`, `/config/*`, `POST\|GET /backup` |
| **Lake** | `/lake/*` |
| **OLAP** | `/run/*` |
| **health** | `/healthz`, `/readyz` |

Clone a Hermes instance per plane: `GET /memory/export`, `GET /ontology` plus export and mappings, `GET /state/export`, `GET /skills/download?all=true`, `GET /config/soul`. Park archives on `POST|GET /backup`. See [ontology](./ontology.md).

Full path list: [API overview](../api.md).

## Planned

MCP is planned. There is no `/mcp` route today. Memory stays HTTP-only.

Lake artifacts are planned NEXT. There is no artifacts HTTP API today.

Face Knowledge Explorer is live at `/face`. Remaining Face screens are NOW and are not live. DIKW Private Brain is NEXT. See [DAPP Face](./dapp-face.md).

## Related

- [Private brain](./private-brain.md)
- [Ontology](./ontology.md)
- [Private lake](./private-lake.md)
- [Private analytics](./private-analytics.md)
- [Architecture](../architecture.md)

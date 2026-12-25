---
title: Authentication
sidebar_label: Authentication
---

# Authentication

Callers attach to DAPP with `DAPP_API_KEY`. HTTP is the live attach path today. MCP is planned LATER and will reuse the same key.

Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Codex, Cursor, ChatGPT, n8n, local agents, and similar callers use this same contract.

## HTTP today

Send `DAPP_API_KEY` on every product route:

- `X-API-Key: <DAPP_API_KEY>`
- or `Authorization: Bearer <DAPP_API_KEY>`

A missing or wrong key returns `401`. Callers never receive Postgres, lake, or warehouse credentials.

Set the key in local `.env` or inject it at deploy time. Never commit the value. Never log it.

```bash
export DAPP_API_KEY=change-me-local-only

curl -H "X-API-Key: $DAPP_API_KEY" \
  "http://localhost:8000/memory/search?query=private%20brain"

curl -H "Authorization: Bearer $DAPP_API_KEY" \
  "http://localhost:8000/memory/search?query=private%20brain"
```

Local example key `change-me-local-only` is for development only. Production `DAPP_ENV=production` rejects that weak key and the other known local placeholders.

## Public routes

These routes need no API key:

| Method | Path | Role |
|--------|------|------|
| `GET` | `/healthz` | Liveness |
| `GET` | `/readyz` | Lake and pgvector readiness |
| `GET` | `/openapi.json` | Machine-readable OpenAPI spec |
| `GET` | `/docs` | Swagger UI |
| `GET` | `/redoc` | ReDoc |
| `GET` | `/face` | DAPP Face shell |

Face map data still sends `DAPP_API_KEY`. The Face shell itself is public so a person can open the UI and paste the key. OpenAPI docs are public so an agent can read the contract before it calls product routes.

## Protected routes

Every other product route requires the key:

| Surface | Paths |
|---------|--------|
| AI | `/memory/*`, `/ontology/*`, `/skills/*`, `/state/*`, `/config/*`, `POST\|GET /backup` |
| Lake | `/lake/*` |
| OLAP | `/run/*` |

Interactive HTTP docs: `http://localhost:8000/docs`. Machine-readable spec: `http://localhost:8000/openapi.json`. Shipped path list: [API](./api.md). Feature pages keep the product detail.

First attach: point any AI agent at `/openapi.json`, and give it `DAPP_API_KEY` from the environment or a local uncommitted file. Keep the key out of chat. Swagger **Authorize** on `/docs` is for a person in the browser. Agents send `X-API-Key` or Bearer on product routes. See [getting started](./getting-started.md).

## Caller contract

1. Talk HTTP only. Do not ask DAPP for database, lake, or warehouse credentials.
2. Send `X-API-Key` or Bearer on every non-public request.
3. Keep `DAPP_API_KEY` in sync between DAPP and every caller.
4. Use the shipped paths on [private brain](./features/private-brain.md), [ontology](./features/ontology.md), [private lake](./features/private-lake.md), [private analytics](./features/private-analytics.md), and [MotherDuck](./motherduck.md).

First-run compose, OpenAPI attach, and secure key handoff: [getting started](./getting-started.md).

## MCP later

MCP attach is planned **LATER**. It is not live. There is no `/mcp` route today.

When MCP ships, it reuses `DAPP_API_KEY`. Until then, agents and orchestrators attach over authenticated HTTP. See [MCP](./mcp.md) and the [roadmap](./roadmap.md).

## Related

- [Integrations](./integrations.md)
- [API](./api.md)
- [Managed analytics](./managed-analytics.md)
- [MotherDuck](./motherduck.md)
- [MCP](./mcp.md)
- [Getting started](./getting-started.md)
- [Who DAPP is for](./icp.md)
- [DAPP Face](./features/dapp-face.md)
- [Roadmap](./roadmap.md)

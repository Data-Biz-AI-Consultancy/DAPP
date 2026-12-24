---
title: AI first
---

# AI first

AI-first means any AI can attach to the private brain. Claude, Cursor, Hermes, n8n, or a local agent sends `DAPP_API_KEY` and uses memories plus the lake. Agents and orchestrators talk to one authenticated HTTP API. They do not receive Postgres, MotherDuck, or `LAKE_S3_*` credentials.

HTTP is the live attach path today. MCP is planned.

## Shipped: authenticated HTTP

OpenAPI tags:

| Tag | Paths |
|-----|--------|
| **AI** | `/memory/*`, `/skills/*`, `/state/*`, `/config/*`, `POST\|GET /backup` |
| **Lake** | `/lake/*` |
| **OLAP** | `/run/*` |
| **health** | `/healthz`, `/readyz` |

Send `X-API-Key` or `Authorization: Bearer` with `DAPP_API_KEY` on every non-health route.

Hermes clone path (per plane, no bundled snapshot route):

- `GET /memory/export`
- `GET /state/export`
- `GET /skills/download?all=true`
- `GET /config/soul`
- Park archives: `POST|GET /backup` (`kind=hermes` or legacy `vectordb`; `kind=dapp` is rejected)

File-based skills default to the lake: `SKILLS_BACKEND=s3` under `hermes/{instance}/skills/`. Local volume is a dev-only fallback.

Full path list: [API overview](../api.md).

## Current status: MCP retired

MCP is **not** mounted. There is no `/mcp` on the FastAPI app. Memory remains HTTP-only via `/memory/*`.

## Planned: MCP

**Planned.** A future MCP surface would reuse the same `DAPP_API_KEY` auth so more AIs can attach to the same private brain. It is not part of the shipped product.

## Planned: artifacts

**Planned.** Artifacts inspired by [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts), stored on the private lake. There is no artifacts HTTP API today.

## Related

- [Memories](./memories.md)
- [Private lake](./private-lake.md)
- [Architecture](../architecture.md)

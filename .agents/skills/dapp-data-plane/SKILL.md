---
name: dapp-data-plane
description: >-
  Use this skill when developing or operating the DAPP headless data control plane:
  dedicated pgvector VectorDB (memories), MotherDuck OLAP jobs, and authenticated
  HTTP APIs consumed by Jager n8n and other apps.
---

# DAPP Data Plane

## Responsibilities

1. **PG Vector** — `dapp-db` (pgvector). Schemas: `m_staging`, `m_embeddings`, `m_fact`, `m_episodic`.
2. **MotherDuck control plane** — dlt / dbt / ML (pipelines live under `src/olap`, `src/dbt`, `src/ml`).
3. **API** — FastAPI in `src/api`. Callers authenticate with `X-API-Key: $DAPP_API_KEY`.

Jager owns n8n orchestration only. CDB stays a separate CRM stack. MCP is deferred.

## Ports (local)

| Service | Host | Internal |
|---------|------|----------|
| `dapp-api` | `8002` | `8000` |
| `dapp-db` | `5434` | `5432` |

Production later joins `jager_network` via Jager-Deployment (same pattern as CDB).

## Env contract

- `DATABASE_URL` — only DAPP's pgvector Postgres
- `MOTHERDUCK_TOKEN` / `MOTHERDUCK_DATABASE` — only on DAPP
- `DAPP_API_KEY` — shared with callers (Jager n8n); never commit real values

## Fresh VectorDB policy

Do **not** migrate Jager `m_*` data. Re-ingest from Notion and other sources into the empty store created by `sql/init/`.

## API surface (bootstrap)

- `GET /healthz` — no auth
- `POST /memory/ingest/{source}`, `/memory/embed`, `/memory/distill`, `/memory/episodic`, `/memory/search`
- `POST /run/ingest/{pipeline}`, `/run/dbt_build`

Stubs return `not_implemented` until pipelines are moved from Jager `src/dapp`.

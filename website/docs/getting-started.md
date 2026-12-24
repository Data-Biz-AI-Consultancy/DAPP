---
sidebar_position: 2
title: Getting started
---

# Getting started

The core local stack is the private lake plus pgvector memories. MotherDuck env is optional until you attach the DWH and run `/run/ingest`, `/run/transform`, or `/run/offload`.

Local Docker Compose is the documented path. Docker files live at the repo root: `Dockerfile`, `docker-compose.yml`, `docker-compose.production.yml`.

## Prerequisites

- Docker and Docker Compose
- Copy `.env.example` to `.env` (local development only; never commit `.env`)
- Set `DAPP_API_KEY`
- `/readyz` needs `LAKE_S3_*` and `DATABASE_URL` (compose defaults point at `dapp-seaweed` and `dapp-db`)
- MotherDuck is optional for the private-machine core. Set `MOTHERDUCK_TOKEN` when you run ingest, transform, or offload jobs.
- OLAP Postgres → MotherDuck sync needs `SOURCE_DATABASE_URL` (no silent `@db` fallback)

## Compose

```bash
cp .env.example .env
# Set DAPP_API_KEY. MotherDuck token is optional until you run /run ingest, transform, or offload.
# For OLAP PG→MD sync, set SOURCE_DATABASE_URL.
docker network create jager_network || true
docker compose up -d --build
```

Compose attaches `dapp-api`, `dapp-db`, and `dapp-seaweed` to the external Docker network `jager_network`. Create that network once, even for a standalone local stack. Sibling services on the same network can call `http://dapp-api:8000`.

| Service | Host port | Notes |
|---------|-----------|--------|
| `dapp-api` | `8000` | FastAPI. Bridge DNS `dapp-api:8000` |
| `dapp-db` | `5432` | Dedicated pgvector memories Postgres |
| `dapp-seaweed` | `9000` / `9333` / `8888` | Private lake S3 + ops UIs |
| `dapp-duckdb-ui` | `4213` | Local-only DuckDB UI against `LAKE_S3_*` |

Production compose does **not** publish `dapp-db` on the host and does **not** include `dapp-duckdb-ui`.

## Auth

All non-health routes require `DAPP_API_KEY` via `X-API-Key` and/or `Authorization: Bearer`. Swagger `/docs` exposes Authorize for both schemes. Missing or wrong key → `401`.

Health probes take no key:

```bash
curl http://localhost:8000/healthz
curl http://localhost:8000/readyz
```

| Probe | Meaning |
|-------|---------|
| `GET /healthz` | Process liveness. No lake, MotherDuck, or auth checks. |
| `GET /readyz` | Lake `LAKE_S3_*` configured and pgvector memories reachable. `503` otherwise. Does not prove MotherDuck connectivity. |

Authenticated smoke for the private-machine core:

```bash
curl -H "X-API-Key: $DAPP_API_KEY" "http://localhost:8000/memory/search?query=demo"
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8000/lake/health
```

Optional OLAP catalog (does not prove a MotherDuck connection):

```bash
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8000/run/ingest/sources
```

For authenticated lake detail, use `GET /lake/health`.

## Optional: run beside another Compose stack

1. Create `jager_network` (once).
2. Attach the other stack to that network.
3. Start this DAPP stack.
4. Set the **same** `DAPP_API_KEY` in both stacks.
5. From the other stack: `wget -qO- http://dapp-api:8000/healthz`.

## Env that matters first

| Variable | Role |
|----------|------|
| `DAPP_API_KEY` | Shared secret for callers |
| `DATABASE_URL` | Dedicated pgvector memories DB (not ops Postgres) |
| `LAKE_S3_ENDPOINT` / `LAKE_S3_ACCESS_KEY` / `LAKE_S3_SECRET_KEY` / `LAKE_S3_BUCKET` | Private lake |
| `SOURCE_DATABASE_URL` | Ops Postgres for OLAP PG→MD sync (optional until you attach MotherDuck ingest from ops Postgres) |
| `MOTHERDUCK_TOKEN` / `MOTHERDUCK_DATABASE` | Optional MotherDuck destination. Required to run ingest, transform, and offload jobs |

See [operators](./operators.md) for GHCR and production compose. Feature details: [private brain](./features/memories.md), [private lake](./features/private-lake.md), [MotherDuck](./features/motherduck.md). Who DAPP is for: [ICP](./icp.md). Why it wins: [USP](./usp.md).

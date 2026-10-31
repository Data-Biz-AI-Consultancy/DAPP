---
name: dapp-data-plane
description: >-
  Use this skill when orienting on DAPP architecture: ownership boundary (VectorDB,
  MotherDuck OLAP/ML, authenticated API), local ports, env contract overview, and
  which sibling skill to open for vector memory, MotherDuck, API auth, or ML work.
---

# DAPP Data Plane (Overview)

Slim orientation skill. For actionable runbooks, open the sibling skills linked below.

## What DAPP owns

1. **PG Vector memories** — dedicated `dapp-db` (pgvector). See [dapp-vector-memory](../dapp-vector-memory/SKILL.md).
2. **MotherDuck control plane** — dlt under [`src/olap/data_ingestion/`](../../../src/olap/data_ingestion/), dbt under [`src/olap/dbt/`](../../../src/olap/dbt/) (OLAP-only). See [dapp-motherduck-olap](../dapp-motherduck-olap/SKILL.md).
3. **Authenticated HTTP API** — FastAPI in [`src/api/`](../../../src/api/). See [dapp-api-auth](../dapp-api-auth/SKILL.md).
4. **ML** — retired for now ([dapp-ml-pipeline](../dapp-ml-pipeline/SKILL.md)); do not re-add without an explicit decision.

## What DAPP does not own

- n8n orchestration / Jager app workflows
- CDB CRM product (call CDB via its REST API; DAPP only syncs CDB → MotherDuck via `ingest_cdb`)
- Shared DB credentials with Jager or CDB
- MCP servers (deferred)

Callers must use **HTTP + `X-API-Key` only**. Do not give Jager or CDB direct Postgres/MotherDuck credentials for DAPP-owned planes.

## Ports (local `docker compose`)

| Service | Host | Container |
|---------|------|-----------|
| `dapp-api` | `8002` | `8000` |
| `dapp-db` | `5434` | `5432` |

Local and production compose both attach to external **`jager_network`** so Jager n8n resolves `http://dapp-api:8000`. Create the network once (`docker network create jager_network || true`) before `docker compose up`. Canonical compose/Dockerfile: [`docker/`](../../../docker/) (root [`docker-compose.yml`](../../../docker-compose.yml) includes them).

### Release / GHCR

- **Staging** (merge to `main`): [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml) → `ghcr.io/.../dapp:staging` (+ `sha-*`).
- **Production** (manual only): [`.github/workflows/release.yml`](../../../.github/workflows/release.yml) → pytest gate → semantic-release → `:production` / `:latest` / `:vX.Y.Z` → **required** `repository_dispatch` to Jager-Deployment (`DEPLOYMENT_PAT`; workflow fails if unset or dispatch fails). Config: [`.releaserc.json`](../../../.releaserc.json).
- **Staging vs production tags:** `:staging` (float, CI on `main`) vs **pinned** `vX.Y.Z` for auditable VPS deploys (`:production` is a convenience float only).
- **Den pull path**: [`docker/docker-compose.production.yml`](../../../docker/docker-compose.production.yml) + [`.env.production.example`](../../../.env.production.example); set `DAPP_IMAGE_TAG`, require strong `DAPP_API_KEY` / `POSTGRES_PASSWORD` / `MOTHERDUCK_TOKEN`.
- Health: `/healthz` (liveness), `/readyz` (VectorDB). `DAPP_ENV=production` rejects weak API keys.

## Env contract (overview)

| Variable | Role |
|----------|------|
| `DATABASE_URL` | DAPP pgvector Postgres (memories / VectorDB) |
| `SOURCE_DATABASE_URL` | Ops Postgres for OLAP sync / reverse ETL / stock ML (Jager DB during extract) |
| `MOTHERDUCK_TOKEN` / `MOTHERDUCK_DATABASE` | MotherDuck destination (OLAP + LinkedIn timeslot ML) |
| `DAPP_API_KEY` | Shared secret for callers; never commit real values |
| `CDB_SERVICE_URL` / `CDB_API_KEY` | CDB REST for `ingest_cdb` |

Full local template: [`.env.example`](../../../.env.example). Details: [dapp-motherduck-olap](../dapp-motherduck-olap/SKILL.md), [dapp-api-auth](../dapp-api-auth/SKILL.md).

## Layout map

```
src/api/          FastAPI control plane (auth, /memory, /run, ML mount)
src/olap/         MotherDuck: data_ingestion/ + dbt/ + reverse_etl.py
src/ai/           AI workloads: connectors/ (sources → staging), memory/ (embed/distill/search)
src/utils/        Runtime clients (`db_clients.py`: source PG / VectorDB / MotherDuck)
src/ai/vectordb/init/          first-boot VectorDB bootstrap (Docker)
src/ai/vectordb/alembic/       Alembic migrations (DATABASE_URL); see src/ai/vectordb/README.md
docker/           Dockerfile + docker-compose.yml (build context = repo root)
.github/workflows CI: pytest + Docker validate
```

## Hard rules

- Do **not** modify Jager or Jager-Deployment from DAPP extract work unless explicitly requested.
- Do **not** migrate Jager `m_*` rows — re-ingest into the empty store from [`src/ai/vectordb/init/`](../../../src/ai/vectordb/init/).
- Prefer additive edits when another agent is copying ML or related trees concurrently.

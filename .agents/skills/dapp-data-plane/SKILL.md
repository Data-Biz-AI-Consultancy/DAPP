---
name: dapp-data-plane
description: >-
  Use this skill when orienting on DAPP architecture: ownership boundary (private lake
  Hermes agent planes, MotherDuck OLAP, file-based skills, durable /state KV, /config/soul,
  authenticated API), local ports, env contract overview, and which sibling skill to open.
---

# DAPP Data Plane (Overview)

Slim orientation skill. For actionable runbooks, open the sibling skills linked below.

## Ownership / routing (locked)

| Data class | Destination |
|------------|-------------|
| Default analytics / CRM sync | MotherDuck via `/run/*` |
| PII / sensitive tabular | Lake `raw/` → `warehouse/` |
| ALL Hermes AI agent durable data | Lake `hermes/{instance}/…` only |

There is **no** lake↔MotherDuck backup plane. Clone via per-plane AI exports (`/memory/export`, `/state/export`, `/skills/download`, `/config/soul`); park archives on `POST|GET /backup`.

## What DAPP owns

1. **Private data lake** — SeaweedFS (local) / R2 or S3 (`LAKE_S3_*`): `warehouse/`, Hermes zone, landing `raw/`. See [dapp-private-lake](../dapp-private-lake/SKILL.md).
2. **Hermes agent planes on the lake** — `config/`, `state/`, `memories/`, `skills/`, `backups/` under `hermes/{instance}/`. Search via DuckDB cosine. Planned: restore PG Vector for memories and similarity search, and add ontology / taxonomy support. See [dapp-lake-memory](../dapp-lake-memory/SKILL.md).
3. **MotherDuck control plane** — dlt under [`src/olap/data_ingestion/`](../../../src/olap/data_ingestion/), transforms under [`src/olap/dbt/`](../../../src/olap/dbt/). See [dapp-motherduck-olap](../dapp-motherduck-olap/SKILL.md).
4. **Agent skills** — lake `hermes/{instance}/skills/{name}/` (`SKILLS_BACKEND=s3` default) or local volume fallback (`SKILLS_ROOT` / `dapp_skills`). See [dapp-skills](../dapp-skills/SKILL.md).
5. **Authenticated HTTP API** — FastAPI in [`src/api/`](../../../src/api/). OpenAPI tags: **OLAP** (`/run/*`), **Lake** (`/lake/*`), **AI** (`/memory/*`, `/skills/*`, `/state/*`, `/config/*`, `POST|GET /backup`), **health** (`/healthz`, `/readyz`). Route `summary`/`description` are agent-oriented (auth, ownership, when-to-use). See [dapp-api-auth](../dapp-api-auth/SKILL.md).
6. **MCP / ML** — retired ([dapp-mcp](../dapp-mcp/SKILL.md), [dapp-ml-pipeline](../dapp-ml-pipeline/SKILL.md)).

## What DAPP does not own

- n8n orchestration / caller app workflows
- CDB CRM product (call CDB via its REST API; DAPP only syncs CDB → MotherDuck via `source=cdb`)
- Shared DB credentials with callers

Callers use **HTTP + `DAPP_API_KEY`** (`X-API-Key` and/or `Authorization: Bearer`).

## Ports (`docker compose` / production)

| Service | Host | Container |
|---------|------|-----------|
| `dapp-api` | `8000` | `8000` |
| `dapp-seaweed` S3 API | `9000` | `9000` |
| `dapp-seaweed` master UI (ops) | `9333` | `9333` |
| `dapp-seaweed` filer UI (ops) | `8888` | `8888` |
| `dapp-duckdb-ui` (local only) | `4213` | `4213` |

Local compose adds **`dapp-duckdb-ui`**. No dedicated memories Postgres service.

Local and production compose attach to external **`jager_network`**. Create once: `docker network create jager_network || true`. Sibling stacks on that network can call `http://dapp-api:8000`.

### Release / GHCR

- **Staging** (merge to `main`): [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml) → `ghcr.io/.../dapp:staging`.
- **Production** (manual): [`.github/workflows/release.yml`](../../../.github/workflows/release.yml) → pytest → semantic-release → GHCR `:vX.Y.Z` / `:X.Y.Z` / `:production` / `:latest`. DAPP publishes only; operators deploy the pinned image.
- Runtime compose artifact: [`docker-compose.production.yml`](../../../docker-compose.production.yml) (`ghcr.io/data-biz-ai-consultancy/dapp:${DAPP_IMAGE_TAG}`).
- Production secret **names**: `DAPP_API_KEY`, `MOTHERDUCK_TOKEN`, `LAKE_S3_ACCESS_KEY`, `LAKE_S3_SECRET_KEY`. See [`.env.production.example`](../../../.env.production.example).
- Health: `/healthz` (liveness), `/readyz` (lake `LAKE_S3_*` configured).

## Env contract (overview)

| Variable | Role |
|----------|------|
| `SOURCE_DATABASE_URL` | Ops Postgres for OLAP PG→MD sync (required for those jobs; not for `/run/offload`) |
| `MOTHERDUCK_TOKEN` / `MOTHERDUCK_DATABASE` | MotherDuck destination (OLAP) |
| `DAPP_API_KEY` | Shared secret for callers |
| `LAKE_S3_*` | Private lake (required for `/readyz` + agent planes) |
| `SKILLS_BACKEND` | Default `s3`; `local` is a dev fallback (`SKILLS_ROOT`) |
| `HERMES_INSTANCE_ID` | Hermes path segment (default `default`) |
| `MEMORY_BACKEND` / `CONFIG_SOUL_BACKEND` / `STATE_KV_BACKEND` | Default `lake`; `memory` for tests |
| `EMBEDDING_*` | Local embedder (ingest `embed: true`, skills reindex) |

## Sibling skills

| Need | Skill |
|------|-------|
| Lake Hermes memories / state / soul / search | [dapp-lake-memory](../dapp-lake-memory/SKILL.md) |
| MotherDuck `/run/*` | [dapp-motherduck-olap](../dapp-motherduck-olap/SKILL.md) |
| Skills packages | [dapp-skills](../dapp-skills/SKILL.md) |
| Lake zones / park / query | [dapp-private-lake](../dapp-private-lake/SKILL.md) |
| Auth / caller contract | [dapp-api-auth](../dapp-api-auth/SKILL.md) |

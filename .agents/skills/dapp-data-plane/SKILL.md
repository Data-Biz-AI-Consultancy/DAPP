---
name: dapp-data-plane
description: >-
  Use this skill when orienting on DAPP architecture: ownership boundary (VectorDB,
  MotherDuck OLAP, file-based skills, durable /state KV, /config/soul, export backup,
  private lake, authenticated API), local ports, env contract overview, and which sibling
  skill to open for vector memory, MotherDuck, skills, private lake, API auth, or ML work.
---

# DAPP Data Plane (Overview)

Slim orientation skill. For actionable runbooks, open the sibling skills linked below.

## What DAPP owns

1. **PG Vector memories** — dedicated `dapp-db` (pgvector). See [dapp-vector-memory](../dapp-vector-memory/SKILL.md).
2. **MotherDuck control plane** — dlt under [`src/olap/data_ingestion/`](../../../src/olap/data_ingestion/), transforms under [`src/olap/dbt/`](../../../src/olap/dbt/) (OLAP-only). See [dapp-motherduck-olap](../dapp-motherduck-olap/SKILL.md).
3. **Agent skills** — file packages on `dapp_skills` → `/data/skills` or lake `hermes/{instance}/skills/` via `SKILLS_BACKEND=s3` (Hermes subset). See [dapp-skills](../dapp-skills/SKILL.md).
4. **Durable agent state KV** — `state.agent_kv` on the same memories DB (`DATABASE_URL` / `get_vector_db_engine`); authenticated `/state/*`. Separate from `/memory` and skill files.
5. **Soul / system-prompt config** — `config.soul` on memories DB; authenticated `/config/soul`. See [dapp-vector-memory](../dapp-vector-memory/SKILL.md).
6. **Export backup** — `POST /backup/create` assembles soul + memory + state + skills into lake `kind=dapp`. Server restore is out of scope (client-side Clone). See [dapp-private-lake](../dapp-private-lake/SKILL.md).
7. **Private data lake** — SeaweedFS (local) / R2 or S3 (`LAKE_S3_*`): Iceberg `warehouse/`, Hermes zone (backups / memories / skills), landing `raw/`. See [dapp-private-lake](../dapp-private-lake/SKILL.md).
8. **Authenticated HTTP API** — FastAPI in [`src/api/`](../../../src/api/). See [dapp-api-auth](../dapp-api-auth/SKILL.md).
9. **MCP** — retired ([dapp-mcp](../dapp-mcp/SKILL.md)); memory is `/memory/*` HTTP only.
10. **ML** — retired for now ([dapp-ml-pipeline](../dapp-ml-pipeline/SKILL.md)); do not re-add without an explicit decision.

## What DAPP does not own

- n8n orchestration / Jager app workflows
- CDB CRM product (call CDB via its REST API; DAPP only syncs CDB → MotherDuck via `source=cdb`)
- Shared DB credentials with Jager or CDB

Callers (n8n, CDB, AI clients) use **HTTP + `DAPP_API_KEY`** (`X-API-Key` and/or `Authorization: Bearer`). Do not give Jager or CDB direct Postgres/MotherDuck credentials for DAPP-owned planes.

## Ports (`docker compose` / production)

| Service | Host | Container |
|---------|------|-----------|
| `dapp-api` | `8000` | `8000` |
| `dapp-db` | `5432` (local only; production internal) | `5432` |
| `dapp-seaweed` S3 API | `9000` | `9000` |
| `dapp-seaweed` master UI (ops) | `9333` | `9333` |
| `dapp-seaweed` filer UI (ops) | `8888` | `8888` |
| `dapp-duckdb-ui` (local only) | `4213` | `4213` |

Local compose adds **`dapp-duckdb-ui`** — DuckDB official UI against `LAKE_S3_*` (no `DAPP_API_KEY`; not in production compose). Override host publish with `DAPP_DUCKDB_UI_PORT`.

Local and production compose both publish SeaweedFS S3 + master/filer (override with `DAPP_SEAWEED_*_PORT`). Master/filer have **no product auth by default** — security hardening (bind/firewall/reverse-proxy) is outstanding. Production keeps VectorDB host-unpublished.

Local and production compose both attach to external **`jager_network`** so Jager n8n resolves `http://dapp-api:8000`. Create the network once (`docker network create jager_network || true`) before `docker compose up`. Canonical compose/Dockerfile at repo root: [`Dockerfile`](../../../Dockerfile), [`docker-compose.yml`](../../../docker-compose.yml), [`docker-compose.production.yml`](../../../docker-compose.production.yml).

### Release / GHCR

- **Staging** (merge to `main`): [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml) → `ghcr.io/.../dapp:staging` (+ `sha-*`).
- **Production** (manual only): [`.github/workflows/release.yml`](../../../.github/workflows/release.yml) → pytest → semantic-release → GHCR `:production` / `:latest` / `:vX.Y.Z` on `ubuntu-latest`, then **deploy** on `runs-on: self-hosted` (compose pull/up, migrate, health smoke). Config: [`.releaserc.json`](../../../.releaserc.json).
- **Self-hosted deploy**: secrets from GitHub Environment **`production`** (no host `.env`); workflow pins `DAPP_IMAGE_TAG=vX.Y.Z`. Required: `DAPP_API_KEY`, `POSTGRES_PASSWORD`, `MOTHERDUCK_TOKEN`, `LAKE_S3_ACCESS_KEY`, `LAKE_S3_SECRET_KEY`. See [`.env.production.example`](../../../.env.production.example).
- **Staging vs production tags:** `:staging` (float, CI on `main`) vs **pinned** `vX.Y.Z` for auditable deploys (`:production` is a convenience float only).
- **Compose path**: [`docker-compose.production.yml`](../../../docker-compose.production.yml); compose interpolates process env from Actions.
- Health: `/healthz` (liveness), `/readyz` (VectorDB). `DAPP_ENV=production` rejects weak API keys.

## Env contract (overview)

| Variable | Role |
|----------|------|
| `DATABASE_URL` | DAPP VectorDB URL — database **`memories`** (schemas staging/embeddings/fact/episodic/state/config); `dapp` DB left empty |
| `SOURCE_DATABASE_URL` | **Required** ops Postgres for OLAP sync / export (no `@db` / `DATABASE_URL` fallback) |
| `MOTHERDUCK_TOKEN` / `MOTHERDUCK_DATABASE` | MotherDuck destination (OLAP) |
| `DAPP_API_KEY` | Shared secret for callers (`X-API-Key` or Bearer); never commit real values |
| `OPENAI_API_KEY` / `OPENAI_MODEL` | Memory distill / episodic (default model `gpt-4o-mini`) |
| `EMBEDDING_MODEL` / `EMBEDDING_DEVICE` | Local embedder (default `all-mpnet-base-v2` / `cpu`) |
| `TORCH_NUM_THREADS` / `OMP_NUM_THREADS` | Torch thread cap (Pavilion default 4) |
| `EMBEDDING_BATCH_SIZE` / `EMBEDDING_MAX_ROWS` | Embed batch (16) and row budget (200) |
| `EMBEDDING_IDLE_UNLOAD_SEC` | Unload the model after idle seconds (`0` keeps it warm; default 900) |
| `HF_HOME` | Hugging Face cache (compose volume `/models/huggingface`) |
| `CDB_SERVICE_URL` / `CDB_API_KEY` | CDB REST for ingest `source=cdb` |
| `SKILLS_ROOT` | Agent skills directory (compose default `/data/skills` on volume `dapp_skills`) |
| `SKILLS_BACKEND` | `local` (volume) or `s3` (lake prefix `hermes/{instance}/skills/{name}/`) |
| `HERMES_INSTANCE_ID` | Hermes path segment for lake skills/backups (default `default`) |
| `LAKE_S3_*` | Private data lake (SeaweedFS locally; R2/S3-swappable). Helpers: [`src/utils/lake_s3.py`](../../../src/utils/lake_s3.py) |
| `LAKEKEEPER_URL` | Optional Iceberg REST catalog (not started in compose) |

Full local template: [`.env.example`](../../../.env.example). Details: [dapp-motherduck-olap](../dapp-motherduck-olap/SKILL.md), [dapp-api-auth](../dapp-api-auth/SKILL.md), [dapp-skills](../dapp-skills/SKILL.md), [dapp-private-lake](../dapp-private-lake/SKILL.md).

## Layout map

```
src/api/          FastAPI control plane (auth, /memory, /skills, /state, /config, /backup, /lake, /run)
src/olap/         MotherDuck: data_ingestion/ + dbt/ + reverse_etl.py
src/ai/           AI workloads: connectors/, memory/, skills/, state/, config/, backup/
src/utils/        Runtime clients (db_clients.py, lake_s3.py when present)
src/ai/vectordb/init/          first-boot VectorDB bootstrap (Docker)
src/ai/vectordb/alembic/       Alembic migrations (DATABASE_URL); see src/ai/vectordb/README.md
Dockerfile + docker-compose*.yml   container definitions (build context = repo root)
.github/workflows CI: pytest + Docker validate
```

## Hard rules

- Do **not** modify Jager or Jager-Deployment from DAPP extract work unless explicitly requested.
- Do **not** migrate Jager `m_*` rows — re-ingest into the empty store from [`src/ai/vectordb/init/`](../../../src/ai/vectordb/init/).
- Prefer additive edits when another agent is copying ML or related trees concurrently.

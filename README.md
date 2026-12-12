# DAPP

Headless data control plane for the Jager ecosystem (VectorDB, MotherDuck OLAP, authenticated API, and MCP).

**Repo:** [Data-Biz-AI-Consultancy/DAPP](https://github.com/Data-Biz-AI-Consultancy/DAPP)

## Responsibilities

1. **PG Vector** — dedicated VectorDB (Notion and other sources; distillation + episodic memories)
2. **MotherDuck control plane** — dlt / dbt ownership of OLAP
3. **API** — the only way other apps (Jager n8n, CDB, etc.) interact with (1) and (2)

Callers use authenticated HTTP only. Memory data is **not** migrated from Jager — re-ingest into the empty VectorDB.

## Local stack

Docker files live under [`docker/`](docker/) (see [`docker/README.md`](docker/README.md)). A root [`docker-compose.yml`](docker-compose.yml) includes that stack so `docker compose up` still works from the repo root.

```bash
cp .env.example .env
# Optional while dual-running with Jager: set SOURCE_DATABASE_URL to Jager Postgres
docker network create jager_network || true
docker compose up -d --build
# VectorDB: localhost:5434 ; API + MCP: localhost:8002
./src/ai/vectordb/migrate.sh stamp head   # first volume only
curl http://localhost:8002/healthz
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8002/run/pipelines
```

Local compose attaches `dapp-api` / `dapp-db` to external `jager_network` so Jager n8n can call `http://dapp-api:8000` (use the same `DAPP_API_KEY` in both stacks). Details: [`docker/README.md`](docker/README.md).

| Service | Host port | Notes |
|---------|-----------|--------|
| `dapp-api` | `8002` | FastAPI (`src/api`); bridge DNS `dapp-api:8000` |
| `dapp-db` | `5434` | pgvector Postgres; first boot [`src/ai/vectordb/init/`](src/ai/vectordb/init/), upgrades via [`src/ai/vectordb/alembic/`](src/ai/vectordb/alembic/) |

## Auth

All non-health routes, including `/mcp`, require `DAPP_API_KEY` via `X-API-Key` and/or `Authorization: Bearer`.

## Memory and MCP

`POST /memory/embed` and `POST /memory/search` run a local `all-mpnet-base-v2` model (768-d) against `dapp-db`. The model loads on first use and unloads after `EMBEDDING_IDLE_UNLOAD_SEC` (default 900). `/memory/distill` and `/memory/episodic` stay stubs.

MCP is on the same API: streamable HTTP `http://localhost:8002/mcp`, or stdio `python -m src.mcp` from the repo root (`PYTHONPATH=.`). Tools and the guarded SQL contract: [`.agents/skills/dapp-mcp/SKILL.md`](.agents/skills/dapp-mcp/SKILL.md).

On an 8 GB DAPP-only host, keep `TORCH_NUM_THREADS=4` and embed batch 16. Compose sets `dapp-api` `mem_limit` from `DAPP_API_MEM_LIMIT` (default `4g`). The Hugging Face cache is the `dapp_hf_cache` volume.

## MotherDuck batch (in repo now)

Copied from Jager `src/dapp` (Jager left unchanged for now):

- [`src/olap/`](src/olap/) — dlt ingest + reverse ETL
- [`src/olap/dbt/`](src/olap/dbt/) — MotherDuck transforms (OLAP-only; not used by AI connectors)
- [`src/utils/db_clients.py`](src/utils/db_clients.py) — runtime engines / dlt destinations (`get_source_db_engine`, `get_vector_db_engine`, …)

Jager-compatible triggers (also under auth):

- `POST /run/ingest_buffer`, `/run/ingest_cdb`, `/run/ingest_linkedin`, …
- `POST /run/dbt_build` (alias `/run/dbt_transform`)
- `POST /run/ingest/{pipeline}` — generic form
- `GET /run/pipelines` — list known jobs

ML routes (`src/ml/`) are **retired** for now — no active use case.

`SOURCE_DATABASE_URL` points at the Jager ops Postgres for sync/reverse-ETL during the extract. `DATABASE_URL` is DAPP’s own VectorDB.

## Layout

- `src/api/` — FastAPI control plane (`/memory`, `/run`, `/mcp`)
- `src/mcp/` — MCP tools (streamable HTTP and `python -m src.mcp`)
- `src/ai/` — source connectors (`connectors/` → staging) and post-staging memory jobs (`memory/`)
- `src/olap/data_ingestion/`, `src/olap/dbt/` — MotherDuck ingest + transforms
- `src/ai/vectordb/` — VectorDB [init bootstrap](src/ai/vectordb/init/README.md) + [Alembic migrations](src/ai/vectordb/README.md) (`m_staging` → embeddings / fact / episodic)
- `docker/` — Dockerfile + compose ([`docker/README.md`](docker/README.md))
- [`AGENTS.md`](AGENTS.md) — core rules + skills index; runbooks under [`.agents/skills/`](.agents/skills/)

## Tests & CI

```bash
pip install -r requirements.txt
pytest
```

GitHub Actions:

| Workflow | Trigger | What it does |
|----------|---------|----------------|
| [CI](.github/workflows/ci.yml) | PR + push to `main` | Pytest; Docker validate (incl. production compose); **on merge** push `:staging` (+ `sha-*`) |
| [Release](.github/workflows/release.yml) | **Manual** only | Pytest gate → semantic release → GHCR `:production` / `:latest` / `:vX.Y.Z` (no auto-dispatch to Jager-Deployment) |

Image: `ghcr.io/data-biz-ai-consultancy/dapp`.

### Production checklist (before cutting a release)

1. CI green on `main` (pytest + Docker validate + staging publish).
2. Secrets ready on Den/VPS: `DAPP_API_KEY` (strong), `POSTGRES_PASSWORD`, `MOTHERDUCK_TOKEN` — see [`.env.production.example`](.env.production.example).
3. GHCR package readable by Den runner PAT (org package permissions).
4. Run **Actions → Release (production) → Run workflow** (Conventional Commits since last tag).
5. Deploy separately via **Jager-Deployment** (manual dispatch / pin `DAPP_IMAGE_TAG=vX.Y.Z`) — DAPP Release does not auto-dispatch.
6. Den pulls `docker/docker-compose.production.yml` with **pinned** `DAPP_IMAGE_TAG=vX.Y.Z` on `jager_network` (`:production` is a floating alias only).
7. Smoke: `/healthz` + `/readyz` on the API.

**Tag policy:** merge to `main` → GHCR `:staging` (float); production release → pin `vX.Y.Z` on the VPS (store in Jager-Deployment `DAPP_IMAGE_TAG` variable for rollbacks).

## License

Proprietary — all rights reserved. See [`LICENSE`](LICENSE). This repository is **not** open source.

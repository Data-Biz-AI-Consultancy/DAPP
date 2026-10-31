# DAPP

Headless data control plane for the Jager ecosystem (VectorDB, MotherDuck OLAP/ML, and API). MCP is deferred.

**Repo:** [Data-Biz-AI-Consultancy/DAPP](https://github.com/Data-Biz-AI-Consultancy/DAPP)

## Responsibilities

1. **PG Vector** — dedicated VectorDB (Notion and other sources; distillation + episodic memories)
2. **MotherDuck control plane** — dlt / dbt / ML ownership of OLAP
3. **API** — the only way other apps (Jager n8n, CDB, etc.) interact with (1) and (2)

Callers use authenticated HTTP only. Memory data is **not** migrated from Jager — re-ingest into the empty VectorDB.

## Local stack

Docker files live under [`docker/`](docker/) (see [`docker/README.md`](docker/README.md)). A root [`docker-compose.yml`](docker-compose.yml) includes that stack so `docker compose up` still works from the repo root.

```bash
cp .env.example .env
# Optional while dual-running with Jager: set SOURCE_DATABASE_URL to Jager Postgres
docker compose up -d --build
curl http://localhost:8002/healthz
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8002/run/pipelines
```

| Service | Host port | Notes |
|---------|-----------|--------|
| `dapp-api` | `8002` | FastAPI (`src/api`) |
| `dapp-db` | `5434` | pgvector Postgres; first boot [`db/init/`](db/init/), upgrades via [`db/alembic/`](db/alembic/) |

## Auth

All non-health routes require `X-API-Key: $DAPP_API_KEY`.

## MotherDuck batch (in repo now)

Copied from Jager `src/dapp` (Jager left unchanged for now):

- [`src/olap/`](src/olap/) — dlt ingest + reverse ETL
- [`src/olap/dbt/`](src/olap/dbt/) — MotherDuck transforms (OLAP-only; not used by AI connectors/ML)
- [`src/ml/`](src/ml/) — LinkedIn timeslot + stock prediction endpoints
- [`src/utils/`](src/utils/) — DB / MotherDuck helpers (`from utils import …`)

Jager-compatible triggers (also under auth):

- `POST /run/ingest_buffer`, `/run/ingest_cdb`, `/run/ingest_linkedin`, …
- `POST /run/dbt_build` (alias `/run/dbt_transform`)
- `POST /run/ingest/{pipeline}` — generic form
- `GET /run/pipelines` — list known jobs

ML (also under auth):

- `POST /predict`, `/evaluate`, `/backtest` — stock (ops Postgres via `SOURCE_DATABASE_URL`)
- `POST /linkedin-timeslot/train-validate`, `/linkedin-timeslot/predict` — MotherDuck

`SOURCE_DATABASE_URL` points at the Jager ops Postgres for sync/reverse-ETL and stock ML during the extract. `DATABASE_URL` is DAPP’s own VectorDB.

## Layout

- `src/api/` — FastAPI control plane
- `src/ai/` — source connectors (`connectors/` → staging) and post-staging memory jobs (`memory/`)
- `src/olap/data_ingestion/`, `src/olap/dbt/` — MotherDuck ingest + transforms
- `src/ml/` — ML routes + pipelines (second extract batch); see [`src/ml/README.md`](src/ml/README.md)
- `db/` — VectorDB [init bootstrap](db/init/README.md) + [Alembic migrations](db/README.md) (`m_staging` → embeddings / fact / episodic)
- `docker/` — Dockerfile + compose ([`docker/README.md`](docker/README.md))
- [`AGENTS.md`](AGENTS.md) — core rules + skills index; runbooks under [`.agents/skills/`](.agents/skills/) (`dapp-data-plane`, `dapp-vector-memory`, `dapp-motherduck-olap`, `dapp-api-auth`, `dapp-ml-pipeline`)

## Tests & CI

```bash
pip install -r requirements.txt
pytest
```

GitHub Actions:

| Workflow | Trigger | What it does |
|----------|---------|----------------|
| [CI](.github/workflows/ci.yml) | PR + push to `main` | Pytest; Docker validate (incl. production compose); **on merge** push `:staging` (+ `sha-*`) |
| [Release](.github/workflows/release.yml) | **Manual** only | Pytest gate → semantic release → GHCR `:production` / `:latest` / `:vX.Y.Z` |

Image: `ghcr.io/data-biz-ai-consultancy/dapp`.

### Production checklist (before cutting a release)

1. CI green on `main` (pytest + Docker validate + staging publish).
2. Secrets ready on Den/VPS: `DAPP_API_KEY` (strong), `POSTGRES_PASSWORD`, `MOTHERDUCK_TOKEN` — see [`.env.production.example`](.env.production.example).
3. GHCR package readable by Den runner PAT (org package permissions).
4. Run **Actions → Release (production) → Run workflow** (Conventional Commits since last tag).
5. Den pulls `docker/docker-compose.production.yml` with `DAPP_IMAGE_TAG=vX.Y.Z` (or `production`) on `jager_network`.
6. Smoke: `/healthz` + `/readyz` on the API.

Optional `DEPLOYMENT_PAT` dispatches `Jager-Deployment` (future **Den**) after a successful release.

## License

Proprietary — all rights reserved. See [`LICENSE`](LICENSE). This repository is **not** open source.

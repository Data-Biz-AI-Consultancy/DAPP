# DAPP

Headless data control plane for the Jager ecosystem (private lake + MotherDuck OLAP, authenticated HTTP API).

**Repo:** [Data-Biz-AI-Consultancy/DAPP](https://github.com/Data-Biz-AI-Consultancy/DAPP)

## Responsibilities

1. **Private lake** — SeaweedFS / R2 / S3 for PII landing (`raw/`), Iceberg (`warehouse/`), and **all Hermes agent durable data** under `hermes/{instance}/`
2. **MotherDuck control plane** — default analytics via dlt ingest, OLAP transformation, lake offload (`/run/*`)
3. **API** — the only way other apps (Jager n8n, CDB, etc.) interact with (1) and (2)

**Routing:** default analytics → `/run/*`; PII/sensitive → `/lake`; Hermes agents → lake `hermes/{instance}/` only. No lake↔MotherDuck backup plane. Hermes memories are lake-only (fresh re-ingest). No MCP; no ML in the active surface.

OpenAPI tags (URL paths stay stable for n8n): **OLAP** (`/run/*`), **Lake** (`/lake/*`), **AI** (`/memory/*`, `/skills/*`, `/state/*`, `/config/*`, `POST|GET /backup`), **health** (`/healthz`, `/readyz`).

## Local stack

Docker definitions live at the repo root: [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml), [`docker-compose.production.yml`](docker-compose.production.yml).

```bash
cp .env.example .env
# Required for OLAP PG→MD sync: set SOURCE_DATABASE_URL to reachable Jager Postgres
# Required for /readyz + agent planes: LAKE_S3_* (compose defaults point at dapp-seaweed)
docker network create jager_network || true
docker compose up -d --build
# API: localhost:8000 ; SeaweedFS S3: localhost:9000 ; DuckDB UI (local): localhost:4213
curl http://localhost:8000/healthz
curl http://localhost:8000/readyz
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8000/run/ingest/sources
```

Local compose attaches `dapp-api` / `dapp-seaweed` to external `jager_network` so Jager n8n can call `http://dapp-api:8000` (use the same `DAPP_API_KEY` in both stacks). No dedicated memories Postgres service.

| Service | Host port | Notes |
|---------|-----------|--------|
| `dapp-api` | `8000` | FastAPI (`src/api`); bridge DNS `dapp-api:8000` |
| `dapp-seaweed` | `9000` / `9333` / `8888` | Private lake S3 + ops UIs |
| `dapp-duckdb-ui` | `4213` | Local-only DuckDB UI against `LAKE_S3_*` |

`dapp-api` lazy-loads the local embedding model. Weights cache in the `dapp_hf_cache` volume (`HF_HOME=/models/huggingface`). `mem_limit` defaults to `4g` (`DAPP_API_MEM_LIMIT`).

### Alongside Jager n8n

1. Create `jager_network` (once).
2. Start Jager app stack (`db` + `n8n`) so n8n is on that network.
3. Start this DAPP stack (above).
4. Set the **same** `DAPP_API_KEY` in Jager `.env` (n8n) and DAPP `.env`.
5. From n8n: `wget -qO- http://dapp-api:8000/healthz`.

## Auth

All non-health routes require `DAPP_API_KEY` via `X-API-Key` and/or `Authorization: Bearer`. Swagger `/docs` exposes Authorize for both schemes. `/readyz` checks lake `LAKE_S3_*` configuration.

## Memory (lake Hermes)

Persisted under `hermes/{instance}/memories/`. Search uses DuckDB cosine over embedding JSON objects.

| Method | Path | Role |
|--------|------|------|
| `POST` | `/memory/ingest` | Agents write free-text → staging (+ optional embed via `embed: true`) |
| `GET` | `/memory/search` | Cosine search over lake embeddings |
| `GET` | `/memory/export` | Stream dump (`format=jsonl` default; `csv` for facts/events) |

## Skills

File-based Cursor-style packages. Default: `SKILLS_BACKEND=s3` on `hermes/{HERMES_INSTANCE_ID}/skills/{name}/` (Hermes subset, not a top-level zone). Local volume is a dev-only fallback. Semantic discovery uses `skills/_embeddings/` (not `/memory/search`).

| Method | Path | Role |
|--------|------|------|
| `GET` | `/skills` | List name + description (frontmatter) |
| `GET` | `/skills/search` | Semantic search → name, description, score |
| `POST` | `/skills/reindex` | Rebuild lake skill embeddings from the store |
| `GET` | `/skills/download?all=true` | Zip of entire skills tree |
| `GET` | `/skills/{name}` | JSON files map |
| `GET` | `/skills/{name}/download` | Zip of skill package |
| `POST` | `/skills` | Upsert `{name, files}` + index sync |
| `DELETE` | `/skills/{name}` | Remove skill + index object |

## State

Durable agent KV on the lake (`hermes/{instance}/state/{namespace}/{key}.json`).

| Method | Path | Role |
|--------|------|------|
| `PUT` | `/state/{namespace}/{key}` | Upsert `{ "value": ..., "ttl_seconds"?: int }` |
| `GET` | `/state/{namespace}/{key}` | Fetch one key |
| `DELETE` | `/state/{namespace}/{key}` | Delete one key |
| `GET` | `/state/export` | Backup export (`?namespace=` optional) |
| `GET` | `/state/{namespace}` | List keys; `?include_values=true` optional |

## Config (soul)

Durable soul on the lake (`hermes/{instance}/config/soul.json`). Keyed by Hermes instance id. OpenAPI tag: **AI** (paths stay `/config/*`).

| Method | Path | Role |
|--------|------|------|
| `GET` | `/config/soul` | Fetch soul (404 if unset); optional `?instance_id=` |
| `PUT` | `/config/soul` | Upsert soul payload; optional `?instance_id=` |

## Hermes durability (OpenAPI **AI**)

Clone a Hermes instance via per-plane AI exports (`GET /memory/export`, `GET /state/export`, `GET /skills/download?all=true`, `GET /config/soul`). Park-only archives live on `/backup` under `hermes/{id}/backups/{ts}/` (or legacy `vectordb` → `memories/{ts}/`). Requires `LAKE_S3_*`.

| Method | Path | Role |
|--------|------|------|
| `POST`/`GET` | `/backup` | Park-only upload / list (`kind=hermes` or legacy `vectordb` park; reject `dapp`) |

## Private lake

SeaweedFS (local) / R2 or S3. **Local compose** also runs DuckDB’s official UI at **`http://localhost:4213`**. See [`.agents/skills/dapp-private-lake/SKILL.md`](.agents/skills/dapp-private-lake/SKILL.md).

| Method | Path | Role |
|--------|------|------|
| `GET` | `/lake/health` | S3 / Lakekeeper readiness |
| `PUT`/`GET` | `/lake/objects` | Landing put / list; `GET /lake/objects/{key}` download |
| `POST` | `/lake/objects/json` | Small JSON put |
| `POST` | `/lake/query` | DuckDB read-only SQL |

## MotherDuck HTTP surface

| Method | Path | Role |
|--------|------|------|
| `GET` | `/run/ingest/sources` | Catalog of ingest `source` ids |
| `POST` | `/run/ingest` | Body `{ "source", "table?", "options?" }` |
| `POST` | `/run/transform` | OLAP data transformation |
| `POST` | `/run/offload` | MotherDuck → private lake (`raw/olap-offload/{ts}/`) |

Ingest sources: `buffer`, `zernio`, `linkedin`, `nager`, `cdb`, `reddit`, `meetup`, `eurostat`, `yahoo_finance`, `manual` (`cdb` covers CDB/CDP; no separate `cdp`).

Copied from Jager `src/dapp` (Jager left unchanged for now):

- [`src/olap/`](src/olap/) — dlt ingest + lake offload (`offload.py`); legacy Postgres reverse ETL CLI only
- [`src/olap/dbt/`](src/olap/dbt/) — MotherDuck transforms (engine behind `/run/transform`; not used by AI staging scripts)
- [`src/utils/db_clients.py`](src/utils/db_clients.py) — runtime engines / dlt destinations

ML routes (`src/ml/`) are **retired** for now — no active use case.

`SOURCE_DATABASE_URL` is **required** for ops Postgres PG→MD sync (no silent `@db` fallback). Public MD move-out is **`POST /run/offload`** → lake (`LAKE_S3_*`), not ops Postgres. Offload is **not** Hermes park-upload (`POST /backup`).

## Layout

- `src/api/` — FastAPI control plane (`/memory`, `/skills`, `/state`, `/config`, `/lake`, `/run`)
- `src/lake/` — private lake service helpers
- `src/utils/lake_s3.py` — S3-compatible lake client (SeaweedFS locally, R2/S3 via `LAKE_S3_*`)
- `src/ai/` — CLI staging scripts (`connectors/`), memory jobs (`memory/`), skills store (`skills/`), soul config (`config/`)
- `src/olap/data_ingestion/`, `src/olap/dbt/` — MotherDuck ingest + transforms
- `Dockerfile`, `docker-compose.yml`, `docker-compose.production.yml` — container definitions at repo root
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
| [Release](.github/workflows/release.yml) | **Manual** only | Pytest → semantic-release → GHCR `:production` / `:latest` / `:vX.Y.Z` → **deploy on `self-hosted` runner** |

Image: `ghcr.io/data-biz-ai-consultancy/dapp`.

### Production / self-hosted

Release **publishes** on GitHub-hosted runners, then **deploys** on `runs-on: self-hosted`. Secrets come from **GitHub Actions** (Environment `production`) — no host `.env`.

1. Install a [self-hosted runner](https://docs.github.com/en/actions/hosting-your-own-runners) (label `self-hosted`; Docker + compose on the host).
2. Create Environment **`production`** and set secrets (see [`.env.production.example`](.env.production.example)):
   - Required: `DAPP_API_KEY`, `MOTHERDUCK_TOKEN`, `LAKE_S3_ACCESS_KEY`, `LAKE_S3_SECRET_KEY`
   - Optional: `SOURCE_DATABASE_URL`, connector keys, etc.
3. Ensure GHCR is readable by the deploy job (`packages: read`).
4. Once: `docker network create jager_network || true`.

Manual pull (export the same names into your shell):

```bash
docker network create jager_network || true
export DAPP_IMAGE_TAG=v1.2.0
export DAPP_API_KEY=... MOTHERDUCK_TOKEN=...
export LAKE_S3_ACCESS_KEY=... LAKE_S3_SECRET_KEY=...
docker compose -f docker-compose.production.yml -p dapp up -d
curl -fsS http://localhost:8000/healthz
curl -fsS http://localhost:8000/readyz
```

### Production checklist (before cutting a release)

1. CI green on `main` (pytest + Docker validate + staging publish).
2. Self-hosted runner online; Environment `production` secrets set (strong keys).
3. GHCR package readable by the deploy job.
4. Run **Actions → Release (production) → Run workflow** (use Conventional Commits: `feat:` / `fix:`).
5. Deploy job pins `DAPP_IMAGE_TAG=vX.Y.Z`, `compose pull && up -d`, smokes `/healthz` + `/readyz`.

**Tag policy:** merge to `main` → GHCR `:staging` (float); production release → pin `vX.Y.Z` on the self-hosted deploy (`:production` is a floating alias only).

| Tag | When |
|-----|------|
| `staging`, `sha-<short>`, `sha-<full>` | After CI passes on push to `main` |
| `production`, `latest`, `vX.Y.Z` | After manual [Release](.github/workflows/release.yml) |

## License

Proprietary — all rights reserved. See [`LICENSE`](LICENSE). This repository is **not** open source.

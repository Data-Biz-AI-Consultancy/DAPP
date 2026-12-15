# DAPP

Headless data control plane for the Jager ecosystem (VectorDB, MotherDuck OLAP, authenticated HTTP API).

**Repo:** [Data-Biz-AI-Consultancy/DAPP](https://github.com/Data-Biz-AI-Consultancy/DAPP)

## Responsibilities

1. **PG Vector** — dedicated VectorDB (Notion and other sources; distillation + episodic memories)
2. **MotherDuck control plane** — dlt ingest, OLAP transformation, reverse export
3. **API** — the only way other apps (Jager n8n, CDB, etc.) interact with (1) and (2)

Callers use authenticated HTTP only. Memory data is **not** migrated from Jager — re-ingest into the empty VectorDB. No MCP; no ML in the active surface.

## Local stack

Docker definitions live at the repo root: [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml), [`docker-compose.production.yml`](docker-compose.production.yml). Build context is the repository root.

```bash
cp .env.example .env
# Required for OLAP sync/export: set SOURCE_DATABASE_URL to reachable Jager Postgres
docker network create jager_network || true
docker compose up -d --build
# VectorDB: localhost:5432 ; API: localhost:8000
./src/ai/vectordb/migrate.sh stamp head   # first volume only (or upgrade head for schema deltas)
curl http://localhost:8000/healthz
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8000/run/ingest/sources
```

Local compose attaches `dapp-api` / `dapp-db` to external `jager_network` so Jager n8n can call `http://dapp-api:8000` (use the same `DAPP_API_KEY` in both stacks).

| Service | Host port | Notes |
|---------|-----------|--------|
| `dapp-api` | `8000` | FastAPI (`src/api`); bridge DNS `dapp-api:8000` |
| `dapp-db` | `5432` | pgvector Postgres; first boot [`src/ai/vectordb/init/`](src/ai/vectordb/init/), upgrades via [`src/ai/vectordb/alembic/`](src/ai/vectordb/alembic/) |

`dapp-api` lazy-loads the local embedding model. Weights cache in the `dapp_hf_cache` volume (`HF_HOME=/models/huggingface`). `mem_limit` defaults to `4g` (`DAPP_API_MEM_LIMIT`). The image installs CPU torch (`uv --torch-backend cpu`).

### Alongside Jager n8n

1. Create `jager_network` (once).
2. Start Jager app stack (`db` + `n8n`) so n8n is on that network.
3. Start this DAPP stack (above).
4. Set the **same** `DAPP_API_KEY` in Jager `.env` (n8n) and DAPP `.env`.
5. From n8n: `wget -qO- http://dapp-api:8000/healthz`.

## Auth

All non-health routes require `DAPP_API_KEY` via `X-API-Key` and/or `Authorization: Bearer`. Swagger `/docs` exposes Authorize for both schemes.

## Memory

| Method | Path | Role |
|--------|------|------|
| `POST` | `/memory/ingest` | Agents write free-text → `staging`/`embeddings.agent_memories` |
| `POST` | `/memory/embed` | Pending staging → embeddings (local `all-mpnet-base-v2`, 768-d) |
| `GET` | `/memory/search` | Cosine search over embeddings (`query`, optional `sources`, `limit`) |
| `POST` | `/memory/distill` | OpenAI → `fact.memory_facts` (`OPENAI_API_KEY`) |
| `POST` | `/memory/episodic` | OpenAI → `episodic.memory_events` |
| `GET` | `/memory/export` | Stream memory dump (`format=jsonl` default; `csv` for facts/events; `tables=facts,events,staging,embeddings`) |

The embedder loads on first use and unloads after `EMBEDDING_IDLE_UNLOAD_SEC` (default 900). VectorDB staging is `agent_memories` only — use `/memory/ingest`.

On an 8 GB DAPP-only host, keep `TORCH_NUM_THREADS=4` and embed batch 16.

## Skills

File-based Cursor-style packages (`SKILL.md` + optional companions). Default storage: volume `dapp_skills` (`SKILLS_ROOT=/data/skills`, `SKILLS_BACKEND=local`). Set `SKILLS_BACKEND=s3` with `LAKE_S3_*` to use lake prefix `hermes/{HERMES_INSTANCE_ID}/skills/{name}/` (default instance `default`; Hermes subset, not a top-level zone). Package bytes are not in VectorDB; semantic discovery uses `embeddings.skills` via `/skills/search` (separate from `/memory/search`). Not repo `.agents/skills/`.

| Method | Path | Role |
|--------|------|------|
| `GET` | `/skills` | List name + description (frontmatter) |
| `GET` | `/skills/search` | Semantic search → name, description, score |
| `POST` | `/skills/reindex` | Rebuild `embeddings.skills` from the store |
| `GET` | `/skills/download?all=true` | Zip of entire skills tree (`skills.zip`); without `all=true` → `400` |
| `GET` | `/skills/{name}` | JSON files map |
| `GET` | `/skills/{name}/download` | Zip of skill package |
| `POST` | `/skills` | Upsert `{name, files}` (must include `SKILL.md`) + index sync |
| `DELETE` | `/skills/{name}` | Remove skill + index row |

## State

Durable agent working-memory KV on the memories DB (`state.agent_kv` via `DATABASE_URL`). Separate from `/memory` (vectors) and `/skills` (files). Namespace/key are lowercase slugs; values capped at ~256 KiB.

| Method | Path | Role |
|--------|------|------|
| `PUT` | `/state/{namespace}/{key}` | Upsert `{ "value": ..., "ttl_seconds"?: int }` |
| `GET` | `/state/{namespace}/{key}` | Fetch one key (404 if missing/expired; lazy-deletes expired) |
| `DELETE` | `/state/{namespace}/{key}` | Delete one key |
| `GET` | `/state/export` | Backup export of non-expired KV (`?namespace=` optional; `?format=json|jsonl`) |
| `GET` | `/state/{namespace}` | List keys (+ `updated_at`); `?include_values=true` optional |

## Config (soul)

Durable agent soul / system-prompt on the memories DB (`config.soul` via `DATABASE_URL`). Keyed by Hermes instance id (`HERMES_INSTANCE_ID` or `default`; override with `?instance_id=`). Required body field: `system_prompt` (string); optional `persona`, `routing`, `metadata` (objects). Payload capped at ~256 KiB.

| Method | Path | Role |
|--------|------|------|
| `GET` | `/config/soul` | Fetch soul (404 if unset); optional `?instance_id=` |
| `PUT` | `/config/soul` | Upsert soul payload; optional `?instance_id=` |

## Backup (export)

Assemble soul + memory dumps + state KV + skills zip into one lake archive (`kind=dapp` → `hermes/{id}/backups/{ts}/`). Requires configured `LAKE_S3_*` (else `503`). Archive size capped at 512 MiB (`400` if exceeded).

| Method | Path | Role |
|--------|------|------|
| `POST` | `/backup/create` | Build zip + upload; optional `?instance_id=`; returns `archive_key`, `manifest_key`, `prefix`, `timestamp`, `checksums` |

### Client-side Clone

1. Call `POST /backup/create` (or download the lake objects under the returned `prefix`).
2. On a new DAPP instance, restore **client-side**: `PUT /config/soul`, re-ingest / apply memory JSONL, `PUT /state/...`, and `POST /skills` (or unzip `skills.zip` into the skills store).
3. **Server restore (`POST /backup/restore`) is OUT OF SCOPE** for this phase — DAPP only exports.

## Private lake

SeaweedFS (local) / R2 or S3 object lake (Hermes backups, landing `raw/`, DuckDB `/lake/query`). **Local compose** also runs DuckDB’s official UI at **`http://localhost:4213`** (`dapp-duckdb-ui` sidecar — interactive SQL against `LAKE_S3_*`, no API key; not in production compose). See [`.agents/skills/dapp-private-lake/SKILL.md`](.agents/skills/dapp-private-lake/SKILL.md).

| Method | Path | Role |
|--------|------|------|
| `GET` | `/lake/health` | S3 / Lakekeeper readiness |
| `POST`/`GET` | `/lake/backups` | Backup upload / list (`kind=hermes\|vectordb\|dapp`) |
| `POST`/`PUT`/`GET` | `/lake/objects` | Landing put / list; `GET /lake/objects/{key}` download |
| `POST` | `/lake/objects/json` | Small JSON put (`content_base64` / `content_text`) |
| `GET`/`POST` | `/lake/query` | Readiness / DuckDB read-only SQL |

## MotherDuck HTTP surface

| Method | Path | Role |
|--------|------|------|
| `GET` | `/run/ingest/sources` | Catalog of ingest `source` ids |
| `POST` | `/run/ingest` | Body `{ "source", "table?", "options?" }` |
| `POST` | `/run/transform` | OLAP data transformation |
| `POST` | `/run/export` | MotherDuck → ops Postgres |

Ingest sources: `buffer`, `zernio`, `linkedin`, `nager`, `cdb`, `reddit`, `meetup`, `eurostat`, `yahoo_finance`, `manual` (`cdb` covers CDB/CDP; no separate `cdp`).

Copied from Jager `src/dapp` (Jager left unchanged for now):

- [`src/olap/`](src/olap/) — dlt ingest + reverse ETL
- [`src/olap/dbt/`](src/olap/dbt/) — MotherDuck transforms (engine behind `/run/transform`; not used by AI staging scripts)
- [`src/utils/db_clients.py`](src/utils/db_clients.py) — runtime engines / dlt destinations

ML routes (`src/ml/`) are **retired** for now — no active use case.

`SOURCE_DATABASE_URL` is **required** for ops Postgres sync/export (no silent `@db` fallback). `DATABASE_URL` is DAPP’s own VectorDB only.

## Layout

- `src/api/` — FastAPI control plane (`/memory`, `/skills`, `/state`, `/config`, `/backup`, `/lake`, `/run`)
- `src/lake/` — private lake service helpers
- `src/utils/lake_s3.py` — S3-compatible lake client (SeaweedFS locally, R2/S3 via `LAKE_S3_*`)
- `src/ai/` — CLI staging scripts (`connectors/`), memory jobs (`memory/`), skills store (`skills/`), soul config (`config/`), backup assemble (`backup/`)
- `src/olap/data_ingestion/`, `src/olap/dbt/` — MotherDuck ingest + transforms
- `src/ai/vectordb/` — VectorDB [init bootstrap](src/ai/vectordb/init/README.md) + [Alembic migrations](src/ai/vectordb/README.md)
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
   - Required: `DAPP_API_KEY`, `POSTGRES_PASSWORD`, `MOTHERDUCK_TOKEN`, `LAKE_S3_ACCESS_KEY`, `LAKE_S3_SECRET_KEY`
   - Optional: `SOURCE_DATABASE_URL`, `OPENAI_API_KEY`, connector keys, etc.
3. Ensure GHCR is readable by the deploy job (`packages: read`).
4. Once: `docker network create jager_network || true`.

Manual pull (export the same names into your shell):

```bash
docker network create jager_network || true
export DAPP_IMAGE_TAG=v1.2.0
export DAPP_API_KEY=... POSTGRES_PASSWORD=... MOTHERDUCK_TOKEN=...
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
5. Deploy job pins `DAPP_IMAGE_TAG=vX.Y.Z`, `compose pull && up -d`, migrates VectorDB, smokes `/healthz` + `/readyz`.

**Tag policy:** merge to `main` → GHCR `:staging` (float); production release → pin `vX.Y.Z` on the self-hosted deploy (`:production` is a floating alias only).

| Tag | When |
|-----|------|
| `staging`, `sha-<short>`, `sha-<full>` | After CI passes on push to `main` |
| `production`, `latest`, `vX.Y.Z` | After manual [Release](.github/workflows/release.yml) |

## License

Proprietary — all rights reserved. See [`LICENSE`](LICENSE). This repository is **not** open source.

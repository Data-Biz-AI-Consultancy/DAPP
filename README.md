![DAPP Face](assets/dapp-face.svg)

# DAPP

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**DAPP** is the private brain for any AI. Open source. Runs on your machine.

**DAPP (Data App)** is the product name. Who DAPP is for: [`docs/ICP.md`](docs/ICP.md). Why DAPP: [`docs/USP.md`](docs/USP.md). Derp Face is the branding idea — DAPP sounds like that. The mascot is **DAPP Face**. Brand system: [`docs/DESIGN.md`](docs/DESIGN.md). Expression gallery: primary, happy, unimpressed, yell, sleepy, smug, troll, and lol.

The brain holds memories, skills, soul, and state. The private lake multiplies that value with files, tables, skills, and later artifacts the brain can see. **DAPP Face** is the human window over the same authenticated API. Face v0 ships Knowledge Explorer at `/face`. MotherDuck is the optional managed analytics attach; the private default is lake + DuckDB, and offload brings warehouse results home to the lake.

Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Then Codex, Cursor, ChatGPT, n8n, local agents, and other HTTP clients attach. Callers send `DAPP_API_KEY`. Other apps talk to DAPP only through this API. DAPP is also for people who use Claude or another proprietary model and want their precious data to stay on a machine they control, so it is not locked in those providers. Teams in healthcare, finance, and banking can host memories, files, and tables on a machine they control.

**Docs:** [data-biz-ai-consultancy.github.io/DAPP](https://data-biz-ai-consultancy.github.io/DAPP/). Public docs start at Who DAPP is for, then Getting started, Features, Integrations, and Roadmap & changelog. The footer uses those same groups.  
**Repo:** [Data-Biz-AI-Consultancy/DAPP](https://github.com/Data-Biz-AI-Consultancy/DAPP)

DAPP stores Hermes memories on dedicated pgvector Postgres, keeps skills/state/soul on a private lake, queries that lake with DuckDB, and can attach MotherDuck when a warehouse job needs it. Those planes stay on the authenticated HTTP API.

## Key features

### 1. Private brain

- **Shipped:** pgvector memories (`POST /memory/ingest`, `GET /memory/search`, `GET /memory/export`), private hosting, and a required CoALA `taxonomy` field (`episodic` | `semantic` | `procedural` | `sensory`) as an API detail. `category` is optional free-form.
- **Shipped:** authenticated HTTP API for Hermes, Claude, Codex, Cursor, ChatGPT, n8n, local agents, and other HTTP clients. Skills, soul, durable state, and ontology sit on this same contract.
- **Shipped:** ontology — operator RDF/OWL vocabulary on the lake (`/ontology/*`), query resolve, optional memory `ontology_concepts`, and explicit lake-table mappings. See [`docs/ONTOLOGY.md`](docs/ONTOLOGY.md).
- **Shipped:** Knowledge Explorer map over pgvector memories (`GET /memory/knowledge-map`, `GET /memory/{id}`, `GET /memory/{id}/neighbors`).
- **Planned NEXT:** DIKW Private Brain. Lake files and tables are Data. Memories are Information. Knowledge is skills, ontology, and the knowledge graph. Wisdom is curated Knowledge. CoALA `taxonomy` stays the shipped cognitive type. There is no DIKW HTTP surface yet.
- **Planned LATER:** hierarchical taxonomy (domains, topics, tags) that organizes memories and artifacts. This is a new organizer, separate from the shipped CoALA `taxonomy` field.
- **Planned LATER:** MCP. Current code still has MCP retired; there is no `/mcp` route.

### 2. Private lake

The lake is the value multiplier: files, tables, skills, and later artifacts the brain can see.

- **Shipped:** 100% private lake, DuckDB-powered, with local structured and unstructured processing (`/lake/*`, local DuckDB UI). File-based agent skills live on the lake.
- **Planned NEXT:** artifacts, DAPP’s take on [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts), stored on the private lake. Public docs: [Artifacts](website/docs/features/artifacts.md).

### 3. DAPP Face

- **Shipped:** Knowledge Explorer at `/face`. Open the map, paste `DAPP_API_KEY`, and drill from embedding-cluster domains to memory types and individual memories.
- **NOW, not live:** remaining Face screens for ingest, skills, soul, state, lake, and analytics.

### 4. Optional managed analytics

- **Private default:** lake + DuckDB.
- **Optional attach:** MotherDuck via `/run/*` (ingest, transform, offload to the lake). Offload brings warehouse results home to the lake.
- **Planned:** deeper data warehouse control plane (TBD).

## Responsibilities

1. **pgvector memories** — dedicated `dapp-db` for `/memory` ingest, search, and export (`MEMORY_BACKEND=postgres`)
2. **Private lake** — SeaweedFS / R2 / S3 for PII landing (`raw/`), Iceberg (`warehouse/`), and Hermes **skills / state / soul / ontology / backups** under `hermes/{instance}/`
3. **MotherDuck (optional managed analytics attach)** — analytics via dlt ingest, OLAP transformation, lake offload (`/run/*`); private default stays lake + DuckDB
4. **API** — the only way other apps interact with (1)–(3)

**Routing:** default analytics → `/run/*`; PII/sensitive → `/lake`; Hermes memories → pgvector; skills/state/soul/ontology → lake `hermes/{instance}/`. No lake↔MotherDuck backup plane. Fresh re-ingest for memories. MCP is **planned** on the product roadmap and remains retired in current code. ML is retired from the active surface.

Memory `category` is optional free-form. Memory `taxonomy` is required: `episodic` | `semantic` | `procedural` | `sensory`. Optional `ontology_concepts` tags memories. **Planned NEXT:** DIKW (Data, Information, Knowledge, Wisdom). Lake files and tables are Data. Memories are Information. Knowledge is skills, ontology, and the knowledge graph. Wisdom is curated Knowledge. Hierarchical taxonomy (domains, topics, tags) is **planned LATER**.

OpenAPI tags: **OLAP** (`/run/*`), **Lake** (`/lake/*`), **AI** (`/memory/*`, `/ontology/*`, `/skills/*`, `/state/*`, `/config/*`, `POST|GET /backup`), **health** (`/healthz`, `/readyz`).

## Local stack

Docker definitions live at the repo root: [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml), [`docker-compose.production.yml`](docker-compose.production.yml).

```bash
cp .env.example .env
# Set DAPP_API_KEY. For OLAP PG→MD sync, set SOURCE_DATABASE_URL to a reachable Postgres.
# Required for /readyz: LAKE_S3_* + DATABASE_URL (compose defaults point at dapp-seaweed / dapp-db)
docker compose up -d --build
# API: localhost:8000 ; pgvector: localhost:5432 ; SeaweedFS S3: localhost:9000 ; DuckDB UI (local): localhost:4213
curl http://localhost:8000/healthz
curl http://localhost:8000/readyz
# OpenAPI (public): http://localhost:8000/openapi.json and http://localhost:8000/docs
# Point any AI agent at /openapi.json. Give it DAPP_API_KEY from the environment or local .env.
# Knowledge Explorer: http://localhost:8000/face
```

Compose puts `dapp-api` / `dapp-db` / `dapp-seaweed` on the default project network. Callers reach the API on the published host port.

| Service | Host port | Notes |
|---------|-----------|--------|
| `dapp-api` | `8000` | FastAPI (`src/api`); bridge DNS `dapp-api:8000` |
| `dapp-db` | `5432` | Dedicated pgvector memories Postgres |
| `dapp-seaweed` | `9000` / `9333` / `8888` | Private lake S3 + ops UIs |
| `dapp-duckdb-ui` | `4213` | Local-only DuckDB UI against `LAKE_S3_*` |

`dapp-api` lazy-loads the local embedding model. Weights cache in the `dapp_hf_cache` volume (`HF_HOME=/models/huggingface`). `mem_limit` defaults to `4g` (`DAPP_API_MEM_LIMIT`).

### Optional: run beside another Compose stack

1. Start this DAPP stack (above).
2. Set the **same** `DAPP_API_KEY` in both stacks.
3. From the host: `curl http://localhost:8000/healthz`.
4. From another container: `wget -qO- http://host.docker.internal:8000/healthz`. On Linux, use the host gateway or the published host address.

## Auth

All product routes require `DAPP_API_KEY` via `X-API-Key` and/or `Authorization: Bearer`. `/healthz`, `/readyz`, `/openapi.json`, `/docs`, and `/redoc` are public. Swagger `/docs` exposes Authorize for both schemes so a person can try routes in the browser. Agents should read `DAPP_API_KEY` from the environment or a local uncommitted file. `/readyz` checks lake `LAKE_S3_*` and pgvector memories (`DATABASE_URL`).

## Memory (pgvector)

Memories are centralized in dedicated pgvector Postgres (`DATABASE_URL`). Search uses pgvector cosine (HNSW).

| Method | Path | Role |
|--------|------|------|
| `POST` | `/memory/ingest` | Agents write titled memories into `memories.agent_memories` with a required embedding |
| `GET` | `/memory/search` | Cosine search over memory embeddings; optional `category`, `taxonomy`, and `concept` filters; response includes query `grounding` |
| `GET` | `/memory/export` | Stream dump of `memories` (`format=jsonl` default, or `csv`) |

## Ontology

Operator RDF/OWL vocabulary on the lake (`hermes/{instance}/ontology/`). DAPP stores and serves meaning. Extraction stays with the caller’s model. Optional: missing vocab does not fail `/readyz`.

| Method | Path | Role |
|--------|------|------|
| `POST` | `/ontology` | Upload one RDF file + `ontology_key` |
| `GET` | `/ontology` | List keys and metadata |
| `GET` | `/ontology/{key}` | Metadata |
| `GET` | `/ontology/{key}/export` | Download RDF (`format=turtle` default) |
| `DELETE` | `/ontology/{key}` | Remove vocab |
| `GET` | `/ontology/resolve` | Ground `query` to concepts; include mapped tables |
| `GET` | `/ontology/mappings` | List table → concept maps |
| `PUT` | `/ontology/mappings` | Upsert `{table, concept, owner?, authoritative?}` |
| `DELETE` | `/ontology/mappings/{table}` | Remove one mapping |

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

Clone a Hermes instance via per-plane AI exports (`GET /memory/export`, `GET /ontology` plus `GET /ontology/{key}/export` and `GET /ontology/mappings`, `GET /state/export`, `GET /skills/download?all=true`, `GET /config/soul`). Park-only archives live on `/backup` under `hermes/{id}/backups/{ts}/` (or legacy `vectordb` → `memories/{ts}/`). Requires `LAKE_S3_*`.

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

- [`src/olap/`](src/olap/) — dlt ingest + lake offload (`offload.py`); legacy Postgres reverse ETL CLI only
- [`src/olap/dbt/`](src/olap/dbt/) — MotherDuck transforms (engine behind `/run/transform`; not used by AI staging scripts)
- [`src/utils/db_clients.py`](src/utils/db_clients.py) — runtime engines / dlt destinations

ML routes (`src/ml/`) are **retired** for now — no active use case.

`SOURCE_DATABASE_URL` is **required** for ops Postgres PG→MD sync (no silent `@db` fallback). Public MD move-out is **`POST /run/offload`** → lake (`LAKE_S3_*`), not ops Postgres. Offload is **not** Hermes park-upload (`POST /backup`).

## Layout

- `src/api/` — FastAPI control plane (`/memory`, `/ontology`, `/skills`, `/state`, `/config`, `/lake`, `/run`)
- `src/lake/` — private lake service helpers
- `src/utils/lake_s3.py` — S3-compatible lake client (SeaweedFS locally, R2/S3 via `LAKE_S3_*`)
- `src/ai/` — CLI staging scripts (`connectors/`), memory jobs (`memory/`), pgvector schema (`vectordb/`), skills store (`skills/`), soul config (`config/`), ontology store (`ontology/`)
- `src/olap/data_ingestion/`, `src/olap/dbt/` — MotherDuck ingest + transforms
- `Dockerfile`, `docker-compose.yml`, `docker-compose.production.yml` — container definitions at repo root
- [`AGENTS.md`](AGENTS.md) — core rules + skills index; runbooks under [`.agents/skills/`](.agents/skills/)
- [`docs/ICP.md`](docs/ICP.md) — who DAPP is for
- [`docs/USP.md`](docs/USP.md) — positioning claims
- [`docs/ONTOLOGY.md`](docs/ONTOLOGY.md) — ontology v1 contract
- [`docs/DESIGN.md`](docs/DESIGN.md) — brand system
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — local setup and pull-request notes
- [`SECURITY.md`](SECURITY.md) — vulnerability reporting

## Tests & CI

```bash
pip install -r requirements.txt
pytest
```

Pytest also runs [`tests/semantic_release_pre1.test.cjs`](tests/semantic_release_pre1.test.cjs) and [`tests/semantic_release_pre1.integration.test.cjs`](tests/semantic_release_pre1.integration.test.cjs) through Node, so a local `node` binary is required. Install the pinned toolchain first: `npm ci --prefix .github/semantic-release`. The integration test drives the real semantic-release `verifyRelease` hook and checks that later steps observe `0.1.0`.

`MEMORY_BACKEND=memory` keeps unit tests in-process. Live pgvector coverage runs when `DAPP_TEST_DATABASE_URL` points at a throwaway `dapp` database (`pgvector/pgvector:1.0.0-pg15`). Do not point that variable at a durable memories volume — the live tests recreate schema and delete rows.

GitHub Actions:

| Workflow | Trigger | What it does |
|----------|---------|----------------|
| [CI](.github/workflows/ci.yml) | PR + push to `main` | Pytest (including live pgvector and the pre-1.0 release plugin); compose config validate; Docusaurus `website` build; **on merge** publish `:staging` (+ `sha-*`) to GHCR |
| [Docs](.github/workflows/docs.yml) | PR + push to `main` | Docusaurus build; **on merge** publish GitHub Pages |
| [Release](.github/workflows/release.yml) | **Manual** only | Pytest (including live pgvector) → leftover `v1+` tag guard → semantic-release → publish GHCR `:production` / `:latest` / `:vX.Y.Z` / `:X.Y.Z` |

Image: `ghcr.io/data-biz-ai-consultancy/dapp`.

This repository **publishes** images to GHCR. It does **not** deploy or hold host secrets. Operators pull a pinned tag and run [`docker-compose.production.yml`](docker-compose.production.yml).

The image pin stays `ghcr.io/data-biz-ai-consultancy/dapp:${DAPP_IMAGE_TAG}`.

Manual pull (export secret **names** into your shell; never commit values):

```bash
export DAPP_IMAGE_TAG=v0.1.0
export DAPP_API_KEY=... MOTHERDUCK_TOKEN=...
export POSTGRES_PASSWORD=... LAKE_S3_ACCESS_KEY=... LAKE_S3_SECRET_KEY=...
docker compose -f docker-compose.production.yml -p dapp pull
docker compose -f docker-compose.production.yml -p dapp up -d
curl -fsS http://localhost:8000/healthz
curl -fsS http://localhost:8000/readyz
# Then point any AI agent at http://localhost:8000/openapi.json
# Give the agent DAPP_API_KEY from the environment or a local uncommitted file.
```

### Production checklist (before cutting a release)

1. CI green on `main` (pytest + compose validate + Docusaurus build + staging publish).
2. GHCR package `dapp` linked to this repository so Actions can push.
3. Run **Actions → Release (production) → Run workflow** (use Conventional Commits: `feat:` / `fix:`). The production line is pre-1.0 (`0.x`). The first 0.x Release publishes **`v0.1.0`**.
4. Confirm GHCR tags `vX.Y.Z`, `X.Y.Z`, `production`, and `latest`.
5. Deploy with `DAPP_IMAGE_TAG=vX.Y.Z` (`:production` is a floating alias only). Until `v0.1.0` is published, leftover GHCR tags from the retired 1.x line may still exist (`v1.4.0`, `latest`, `production`).

**Tag policy:** merge to `main` → GHCR `:staging` (float); production release → publish pin `vX.Y.Z` on the `0.x` line.

**Last-release detection:** semantic-release reads git tags matching `vX.Y.Z` on `main`. It does not read `pyproject.toml`, [`CHANGELOG.md`](CHANGELOG.md), or GHCR. After the retired `v1.*` tags are gone, core semantic-release would publish `1.0.0` because no previous tag exists. Plugin `verifyRelease` cannot rewrite that value: semantic-release cloneDeep()s the plugin context, so a mutation never reaches later steps. [`.github/semantic-release-pre1-run.cjs`](.github/semantic-release-pre1-run.cjs) sets the first version to `0.1.0`; [`.github/semantic-release-pre1.cjs`](.github/semantic-release-pre1.cjs) refuses any next version that is not the resolved `0.x` value. Later 0.x releases increment from the latest `v0.*` tag.

| Tag | When |
|-----|------|
| `staging`, `sha-<short>`, `sha-<full>` | After CI passes on push to `main` |
| `production`, `latest`, `vX.Y.Z`, `X.Y.Z` | After manual [Release](.github/workflows/release.yml) |

## Planned

Roadmap labels: NOW, NEXT, LATER. Planned items are not live. See [website/docs/roadmap.md](website/docs/roadmap.md).

- **NOW:** remaining DAPP Face screens beyond Knowledge Explorer.
- **NEXT:** DIKW Private Brain. Lake files and tables are Data; memories are Information; Knowledge is skills, ontology, and the knowledge graph; Wisdom is curated Knowledge.
- **NEXT:** artifacts on the private lake (DAPP’s take on [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts)).
- **LATER:** hierarchical taxonomy (domains, topics, tags) for memories and artifacts — a new organizer, separate from the shipped CoALA `taxonomy` field.
- **LATER:** MCP (product roadmap). Current code still has MCP retired; there is no `/mcp` route.
- **LATER:** deeper data warehouse control plane (TBD).

## License

MIT. See [`LICENSE`](LICENSE).

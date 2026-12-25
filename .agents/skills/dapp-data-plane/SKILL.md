---
name: dapp-data-plane
description: >-
  Use this skill when orienting on DAPP architecture: ownership boundary (private lake
  pgvector memories, lake Hermes planes, MotherDuck OLAP, file-based skills, durable
  /state KV, /config/soul, authenticated API), local ports, env contract overview, and
  which sibling skill to open.
---

# DAPP Data Plane (Overview)

DAPP is the private brain for any AI. Open source. Runs on your machine. The private lake multiplies that brain. MotherDuck is an optional DWH attach. DAPP Face is the mascot. Face v0 Knowledge Explorer is live at `/face`. Who DAPP is for includes people who use Claude or another proprietary model and want their precious data to stay on a machine they control, so it is not locked in those providers. It also includes teams in healthcare, finance, and banking that need memories, files, and tables under operator control on a machine they host. Slim orientation skill. For actionable runbooks, open the sibling skills linked below.

Public docs: [https://data-biz-ai-consultancy.github.io/DAPP/](https://data-biz-ai-consultancy.github.io/DAPP/). Positioning: [docs/ICP.md](../../../docs/ICP.md), [docs/USP.md](../../../docs/USP.md). Brand system: [docs/DESIGN.md](../../../docs/DESIGN.md).

## Ownership / routing (locked)

| Data class | Destination |
|------------|-------------|
| Default analytics / CRM sync | MotherDuck via `/run/*` |
| PII / sensitive tabular | Lake `raw/` → `warehouse/` |
| Hermes memories + similarity search | Dedicated pgvector Postgres (`dapp-db`) |
| Hermes skills / state / soul / ontology / backups | Lake `hermes/{instance}/…` |

There is **no** lake↔MotherDuck backup plane. Clone via per-plane AI exports (`/memory/export`, `/ontology` + export + mappings, `/state/export`, `/skills/download`, `/config/soul`); park archives on `POST|GET /backup`.

## What DAPP owns

1. **Private data lake** — SeaweedFS (local) / R2 or S3 (`LAKE_S3_*`): `warehouse/`, Hermes zone, landing `raw/`. See [dapp-private-lake](../dapp-private-lake/SKILL.md).
2. **pgvector memories** — dedicated `dapp-db` (`MEMORY_BACKEND=postgres`). `/memory` ingest/search/export plus knowledge-map. Face Knowledge Explorer reads that map. See [dapp-vector-memory](../dapp-vector-memory/SKILL.md).
3. **Hermes lake planes** — `config/`, `state/`, `skills/`, `ontology/`, `backups/` under `hermes/{instance}/`. See [dapp-lake-memory](../dapp-lake-memory/SKILL.md) and [dapp-ontology](../dapp-ontology/SKILL.md).
4. **MotherDuck (optional DWH attach)** — dlt under [`src/olap/data_ingestion/`](../../../src/olap/data_ingestion/), transforms under [`src/olap/dbt/`](../../../src/olap/dbt/). Private default is lake + DuckDB. See [dapp-motherduck-olap](../dapp-motherduck-olap/SKILL.md). Public docs: [website/docs/managed-analytics.md](../../../website/docs/managed-analytics.md) and [website/docs/motherduck.md](../../../website/docs/motherduck.md).
5. **Agent skills** — lake `hermes/{instance}/skills/{name}/` (`SKILLS_BACKEND=s3` default) or local volume fallback (`SKILLS_ROOT` / `dapp_skills`). See [dapp-skills](../dapp-skills/SKILL.md).
6. **Authenticated HTTP API** — FastAPI in [`src/api/`](../../../src/api/). OpenAPI tags: **OLAP** (`/run/*`), **Lake** (`/lake/*`), **AI** (`/memory/*`, `/ontology/*`, `/skills/*`, `/state/*`, `/config/*`, `POST|GET /backup`), **health** (`/healthz`, `/readyz`). Route `summary`/`description` are agent-oriented (auth, ownership, when-to-use). See [dapp-api-auth](../dapp-api-auth/SKILL.md).
7. **MCP** — planned on the product roadmap; still retired in current code (no `/mcp`). See [dapp-mcp](../dapp-mcp/SKILL.md).
8. **ML** — retired; not a key feature. See [dapp-ml-pipeline](../dapp-ml-pipeline/SKILL.md).

## Shipped vs planned

- **Shipped memories:** pgvector `/memory/ingest|search|export`; required CoALA `taxonomy` (`episodic` | `semantic` | `procedural` | `sensory`); optional free-form `category`; optional `ontology_concepts`.
- **Shipped ontology:** lake RDF vocabulary, `/ontology` upload/resolve/mappings. Optional; missing vocab does not fail `/readyz`. See [dapp-ontology](../dapp-ontology/SKILL.md).
- **Shipped Face v0:** Knowledge Explorer at `/face` over pgvector memories.
- **NOW, not live:** remaining DAPP Face screens (ingest, skills, soul, state, lake, analytics).
- **NEXT, not live:** DIKW Private Brain (lake files and tables are Data; memories are Information; Knowledge is skills, ontology, and the knowledge graph; Wisdom is curated Knowledge); lake artifacts.
- **LATER, not live:** hierarchical taxonomy (domains, topics, tags) as a separate organizer for memories and artifacts; MCP; deeper warehouse control plane.
- Do not invent `/mcp`, artifact endpoints, or DIKW promote routes. Current HTTP remains the shipped `/memory`, `/ontology`, `/skills`, `/state`, `/config`, `/lake`, `/run`, `/backup` surfaces. Keep retired `/memory/distill` removed.

## What DAPP does not own

- n8n orchestration / caller app workflows
- CDB CRM product (call CDB via its REST API; DAPP only syncs CDB → MotherDuck via `source=cdb`)
- Shared DB credentials with callers

Callers use **HTTP + `DAPP_API_KEY`** (`X-API-Key` and/or `Authorization: Bearer`). First attach: point any AI agent at public `GET /openapi.json`, and give it `DAPP_API_KEY` from the environment or a local uncommitted file. See [dapp-api-auth](../dapp-api-auth/SKILL.md) and [website/docs/getting-started.md](../../../website/docs/getting-started.md).

## Ports (`docker compose` / production)

| Service | Host | Container |
|---------|------|-----------|
| `dapp-api` | `8000` | `8000` |
| `dapp-db` (local) | `5432` | `5432` |
| `dapp-seaweed` S3 API | `9000` | `9000` |
| `dapp-seaweed` master UI (ops) | `9333` | `9333` |
| `dapp-seaweed` filer UI (ops) | `8888` | `8888` |
| `dapp-duckdb-ui` (local only) | `4213` | `4213` |

Local compose adds **`dapp-duckdb-ui`**. Production `dapp-db` is internal-only (no host publish).

Local and production compose use the default project network. Callers reach the API on the published host port (`8000` by default). Other containers can use `http://host.docker.internal:8000`.

### Release / GHCR

- **Staging** (merge to `main`): [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml) → pytest (in-process + live pgvector + Node pre-1.0 release-plugin tests) → compose validate → Docusaurus `website` build → `ghcr.io/.../dapp:staging`.
- **Production** (manual): [`.github/workflows/release.yml`](../../../.github/workflows/release.yml) → pytest (in-process + live pgvector + Node pre-1.0 release-plugin tests) → leftover `v1+` git tag guard → semantic-release via [`.github/semantic-release-pre1-run.cjs`](../../../.github/semantic-release-pre1-run.cjs) → GHCR `:vX.Y.Z` / `:X.Y.Z` / `:production` / `:latest`. Production versions stay on the pre-1.0 `0.x` line; the first 0.x Release is `v0.1.0`. Last-release detection uses git tags matching `vX.Y.Z` ([`.releaserc.json`](../../../.releaserc.json), [`.github/semantic-release-pre1.cjs`](../../../.github/semantic-release-pre1.cjs)), not `pyproject.toml` or GHCR. Core semantic-release cloneDeep()s plugin context, so `verifyRelease` cannot rewrite the version later steps use; the runner sets the first version to `0.1.0` and the plugin refuses any other next version. DAPP publishes only; operators deploy the pinned image.
- Runtime compose artifact: [`docker-compose.production.yml`](../../../docker-compose.production.yml) (`ghcr.io/data-biz-ai-consultancy/dapp:${DAPP_IMAGE_TAG}`).
- Production secret **names**: `DAPP_API_KEY`, `POSTGRES_PASSWORD`, `MOTHERDUCK_TOKEN`, `LAKE_S3_ACCESS_KEY`, `LAKE_S3_SECRET_KEY`. See [`.env.production.example`](../../../.env.production.example).
- Health: `/healthz` (liveness), `/readyz` (lake `LAKE_S3_*` + pgvector memories).

## Env contract (overview)

| Variable | Role |
|----------|------|
| `DATABASE_URL` / `VECTOR_DATABASE_URL` | Dedicated pgvector memories DB (not ops Postgres) |
| `SOURCE_DATABASE_URL` | Ops Postgres for OLAP PG→MD sync (required for those jobs; not for `/run/offload`) |
| `MOTHERDUCK_TOKEN` / `MOTHERDUCK_DATABASE` | MotherDuck destination (OLAP) |
| `DAPP_API_KEY` | Shared secret for callers |
| `LAKE_S3_*` | Private lake (required for `/readyz` + skills/state/soul) |
| `SKILLS_BACKEND` | Default `s3`; `local` is a dev fallback (`SKILLS_ROOT`) |
| `HERMES_INSTANCE_ID` | Hermes path / memory `instance_id` (default `default`) |
| `MEMORY_BACKEND` | Default `postgres`; `memory` for tests |
| `CONFIG_SOUL_BACKEND` / `STATE_KV_BACKEND` / `ONTOLOGY_BACKEND` | Default `lake`; `memory` for tests |
| `EMBEDDING_*` | Local embedder (`/memory/ingest`, skills reindex) |

## Sibling skills

| Need | Skill |
|------|-------|
| pgvector memories / search | [dapp-vector-memory](../dapp-vector-memory/SKILL.md) |
| Ontology vocabulary / resolve | [dapp-ontology](../dapp-ontology/SKILL.md) |
| Lake state / soul | [dapp-lake-memory](../dapp-lake-memory/SKILL.md) |
| MotherDuck `/run/*` | [dapp-motherduck-olap](../dapp-motherduck-olap/SKILL.md) |
| Skills packages | [dapp-skills](../dapp-skills/SKILL.md) |
| Lake zones / park / query | [dapp-private-lake](../dapp-private-lake/SKILL.md) |
| Auth / caller contract | [dapp-api-auth](../dapp-api-auth/SKILL.md) |

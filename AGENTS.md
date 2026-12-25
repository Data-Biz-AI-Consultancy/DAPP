# AGENTS.md

## Product positioning

**DAPP** is the private brain for any AI. Open source. Runs on your machine. The private lake multiplies that brain: files, tables, skills, and later artifacts the brain can see. **DAPP Face** is the human window over the same authenticated API. Face v0 ships Knowledge Explorer at `/face`. MotherDuck is the optional managed analytics attach; the private default is lake + DuckDB, and offload brings warehouse results home to the lake.

**DAPP (Data App)** is the product name. Derp Face is the branding idea; the mascot is **DAPP Face**. Who DAPP is for: [`docs/ICP.md`](docs/ICP.md). Positioning claims: [`docs/USP.md`](docs/USP.md). Brand system: [`docs/DESIGN.md`](docs/DESIGN.md). Public docs: [https://data-biz-ai-consultancy.github.io/DAPP/](https://data-biz-ai-consultancy.github.io/DAPP/). When positioning changes, keep ICP, USP, README, skills, and the public docs in sync.

Shipped today: pgvector memories with required CoALA `taxonomy`, ontology vocabulary (`/ontology/*`), authenticated HTTP API, DAPP Face Knowledge Explorer (`/face`), 100% private lake with DuckDB processing, and MotherDuck `/run/*` as an optional warehouse attach.

Callers: Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Then Codex, Cursor, ChatGPT, n8n, local agents, and other HTTP clients attach with authenticated HTTP and `DAPP_API_KEY`. MCP remains planned. DAPP is also for people who use Claude or another proprietary model and want their precious data to stay on a machine they control, so it is not locked in those providers. Teams in healthcare, finance, and banking can host memories, files, and tables on a machine they control. Do not claim HIPAA, SOC 2, banking, or other compliance certification.

Ontology is shipped: operator RDF/OWL vocabulary on `hermes/{instance}/ontology/`, authenticated `/ontology/*`, optional memory `ontology_concepts`, and explicit lake-table mappings. See [dapp-ontology](.agents/skills/dapp-ontology/SKILL.md) and [`docs/ONTOLOGY.md`](docs/ONTOLOGY.md). CoALA `taxonomy`, hierarchical taxonomy, ontology, and planned DIKW stay separate organizers.

**NOW (do not document as live until shipped):**
- Remaining DAPP Face screens beyond Knowledge Explorer (ingest, skills, soul, state, lake, analytics). Knowledge Explorer is shipped.

**Planned (do not implement unless asked; do not document as live):**
- **NEXT:** DIKW Private Brain. Lake files and tables are Data. Skill files sit on the lake as objects; skill content is Knowledge. Memories are Information. Knowledge is skills, ontology, and the knowledge graph. Wisdom is curated Knowledge. Source rows stay at their original level. Soul stays identity; Wisdom is curated Knowledge. Skills, ontology, the lake, and memories ship today. Do not add DIKW columns, promote routes, or Face DIKW layers until DIKW ships. Keep retired `/memory/distill` removed.
- Hierarchical taxonomy (domains, topics, tags) organizing memories and artifacts. This is a new organizer, separate from the shipped CoALA `taxonomy` field (`episodic` | `semantic` | `procedural` | `sensory`). LATER.
- MCP. Product roadmap lists MCP as planned. Current code still has MCP retired — no `/mcp`. See [dapp-mcp](.agents/skills/dapp-mcp/SKILL.md). LATER.
- Artifacts on the private lake (DAPP’s take on [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts)). NEXT.
- Deeper data warehouse control plane (TBD). MotherDuck `/run/*` is the shipped optional managed analytics attach. LATER.

ML under `src/ml/` remains retired and is not a key feature. See [dapp-ml-pipeline](.agents/skills/dapp-ml-pipeline/SKILL.md).

## Vibe Coding Instructions & Core Rules

### 1. Documentation & Skill Integrity (Mandatory)
- **All documentation and skill runbooks (`SKILL.md`) must always be kept up to date per code change.**
- Whenever modifying, adding, or removing APIs, lake Hermes layouts, MotherDuck pipelines, dbt models, or env contracts:
  - Inspect relevant documentation under root and colocated `README.md` files (e.g. [Root README](README.md), [OLAP](src/olap/README.md)).
  - Inspect and update all matching **`.agents/skills/<skill_name>/SKILL.md`** files.
  - Keep the Docusaurus docs site ([https://data-biz-ai-consultancy.github.io/DAPP/](https://data-biz-ai-consultancy.github.io/DAPP/)) in sync with README and skills.
  - In project markdown files, always use relative paths for file links (e.g. `[API](src/api/main.py)`), never absolute `file:///` URIs.
  - Synchronize code, documentation, and skill definitions within the same change/PR.

### 2. Architectural Boundary (Mandatory)
- **DAPP owns**: private data lake (SeaweedFS locally / R2 or S3), dedicated pgvector memories Postgres (`dapp-db`), MotherDuck control plane (OLAP), file-based agent skills on the lake (`SKILLS_BACKEND=s3` default), Hermes lake planes under `hermes/{instance}/` (config/state/skills/ontology/backups), and the public HTTP API for those planes.
- **Routing rules (locked)**:
  - Default analytics / CRM sync → MotherDuck via `/run/*`
  - PII / sensitive tabular → lake `raw/` → promote to `warehouse/`
  - Hermes memories + similarity search → dedicated pgvector Postgres only (`MEMORY_BACKEND=postgres`, `DATABASE_URL`)
  - Hermes skills / state / soul / ontology / backups → lake `hermes/{instance}/…` only (not MotherDuck, not ops Postgres)
  - No lake↔MotherDuck “backup” plane; clone via per-plane AI exports (`/memory/export`, `/ontology` + export + mappings, `/state/export`, `/skills/download`, `/config/soul`) and park archives on `POST|GET /backup`
- **DAPP does not own**: n8n orchestration, CDB CRM UI/API product surface, or caller application workflows.
- Other apps interact **only via authenticated HTTP** (`X-API-Key` or `Authorization: Bearer`). No shared DB credentials with callers.
- OpenAPI tags: **OLAP** (`/run/*`), **Lake** (`/lake/*`), **AI** (`/memory/*`, `/ontology/*`, `/skills/*`, `/state/*`, `/config/*`, `POST|GET /backup`), **health** (`/healthz`, `/readyz`).
- Do **not** modify caller or deployment repos from DAPP work unless the user explicitly asks.
- Memory is HTTP-only (`/memory/*`) on pgvector. MCP is **planned** on the product roadmap and remains retired in current code — see [dapp-mcp](.agents/skills/dapp-mcp/SKILL.md).
- Hermes memories are pgvector-backed — fresh re-ingest; do not migrate historical DB rows. See [dapp-vector-memory](.agents/skills/dapp-vector-memory/SKILL.md).
- Memory `category` is optional free-form. Memory `taxonomy` is required CoALA: `episodic` | `semantic` | `procedural` | `sensory`. Optional `ontology_concepts` tags memories. **Planned NEXT:** DIKW refinement (lake files/tables as Data; memories as Information; skills, ontology, and the knowledge graph as Knowledge; Wisdom as curated Knowledge) as a separate stage. **Planned LATER:** hierarchical taxonomy (domains, topics, tags) as a separate organizer.

### 3. Secrets & Local Environment Discipline (Mandatory)
- The [`.env`](.env.example) file at the workspace root is **strictly for local development only** and must never be committed.
- Never log plain-text API keys, MotherDuck tokens, DB credentials, or `LAKE_S3_*` secrets.
- This product repo publishes GHCR images and does **not** deploy. Operators inject production secrets at deploy time; never commit secrets or write them to a host `.env`.

### 4. Code Quality
- Prefer exact dependency pins in `requirements.txt` / `pyproject.toml`.
- Code files should stay under ~400–500 lines; split modules when approaching that limit.
- Ensure all files end with **exactly one single trailing newline**.
- Run `pytest` (or the project’s documented test command) before finalizing substantive changes. CI pytest also runs live pgvector tests against `DAPP_TEST_DATABASE_URL`.
- Keep Docker definitions at the repo root (`Dockerfile`, `docker-compose.yml`, `docker-compose.production.yml`); update [`.github/workflows/ci.yml`](.github/workflows/ci.yml) when compose/Dockerfile contracts change.
- DAPP CI publishes GHCR images only. Staging tags publish on merge to `main`; production tags only via manual [Release](.github/workflows/release.yml) (semantic-release → GHCR). Production versions stay on the pre-1.0 `0.x` line (first 0.x release: `v0.1.0`). Operators deploy a pinned `vX.Y.Z` image. Do not auto-release on push.

---

## Repository Skills Index (`.agents/skills/`)

Operational procedures and deep runbooks live as progressive skills:

- **[dapp-data-plane](.agents/skills/dapp-data-plane/SKILL.md)**: Overall architecture, ownership boundary, ports (`8000`, `5432`), env contract overview, and pointers to sibling skills.
- **[dapp-vector-memory](.agents/skills/dapp-vector-memory/SKILL.md)**: Dedicated pgvector memories (`dapp-db`), `/memory` ingest/search/export, HNSW cosine search, `DATABASE_URL`, fresh re-ingest policy, CoALA `taxonomy`, optional `ontology_concepts`.
- **[dapp-ontology](.agents/skills/dapp-ontology/SKILL.md)**: Operator RDF/OWL vocabulary on lake `hermes/{instance}/ontology/`, `/ontology` upload/resolve/mappings, query grounding, `ONTOLOGY_BACKEND`.
- **[dapp-lake-memory](.agents/skills/dapp-lake-memory/SKILL.md)**: Lake Hermes `/state` KV and `/config/soul`. Live memories are pgvector. Ontology vocabulary is a sibling Hermes plane — see dapp-ontology.
- **[dapp-mcp](.agents/skills/dapp-mcp/SKILL.md)**: MCP is **planned** on the product roadmap and still **retired** in current code (no `/mcp`); skill kept as a restore checklist.
- **[dapp-motherduck-olap](.agents/skills/dapp-motherduck-olap/SKILL.md)**: dlt OLAP pipelines, transform engine, `SOURCE_DATABASE_URL`, `/run/ingest` + `/run/transform` + `/run/offload` (MD → lake).
- **[dapp-api-auth](.agents/skills/dapp-api-auth/SKILL.md)**: `X-API-Key` or Bearer auth, public `/healthz`, `/readyz`, `/openapi.json`, `/docs`, and `/redoc`, protected routes (`/memory`, `/ontology`, `/run`, `/skills`, `/state`, `/config`, `/lake`, `/backup`), caller contract for n8n/CDB and other HTTP clients.
- **[dapp-skills](.agents/skills/dapp-skills/SKILL.md)**: File-based agent skills on lake `hermes/{instance}/skills/` (`SKILLS_BACKEND=s3` default) or local volume fallback, authenticated `/skills` CRUD + search/reindex.
- **[dapp-private-lake](.agents/skills/dapp-private-lake/SKILL.md)**: Private lake zones (`warehouse/` / Hermes / `raw/`), `LAKE_S3_*`, `/lake` surface, DuckDB query; park uploads (`POST|GET /backup`) are OpenAPI **AI**.
- **[dapp-ml-pipeline](.agents/skills/dapp-ml-pipeline/SKILL.md)**: ML under `src/ml/` is **retired** (no active use case; not a key feature); skill kept as a restore checklist.

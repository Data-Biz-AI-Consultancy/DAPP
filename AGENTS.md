# AGENTS.md

## Vibe Coding Instructions & Core Rules

### 1. Documentation & Skill Integrity (Mandatory)
- **All documentation and skill runbooks (`SKILL.md`) must always be kept up to date per code change.**
- Whenever modifying, adding, or removing APIs, VectorDB schemas, MotherDuck pipelines, dbt models, ML routes, or env contracts:
  - Inspect relevant documentation under root and colocated `README.md` files (e.g. [Root README](README.md), [OLAP](src/olap/README.md)).
  - Inspect and update all matching **`.agents/skills/<skill_name>/SKILL.md`** files.
  - In project markdown files, always use relative paths for file links (e.g. `[API](src/api/main.py)`), never absolute `file:///` URIs.
  - Synchronize code, documentation, and skill definitions within the same change/PR.

### 2. Architectural Boundary (Mandatory)
- **DAPP owns**: dedicated pgvector Postgres (memories — including durable `/state` KV on `state.agent_kv` and `/config/soul` on `config.soul`), MotherDuck control plane (OLAP), file-based agent skills (local volume or lake S3), private data lake (SeaweedFS locally / R2 or S3), export-phase backup (`POST /backup/create` → lake `kind=dapp`), and the public HTTP API for those planes. Server-side restore (`POST /backup/restore`) is out of scope.
- **DAPP does not own**: n8n orchestration, CDB CRM UI/API product surface, or Jager application workflows.
- Other apps (Jager n8n, CDB, etc.) interact **only via authenticated HTTP** (`X-API-Key` or `Authorization: Bearer`). No shared DB credentials with Jager or CDB.
- Do **not** modify the Jager or Jager-Deployment repos from DAPP work unless the user explicitly asks.
- Memory is HTTP-only (`/memory/*`). MCP is retired — see [dapp-mcp](.agents/skills/dapp-mcp/SKILL.md).
- Fresh VectorDB only — do **not** migrate Jager `m_*` data; re-ingest into schemas from [`src/ai/vectordb/init/`](src/ai/vectordb/init/). Versioned schema changes: Alembic under [`src/ai/vectordb/alembic/`](src/ai/vectordb/alembic/).

### 3. Secrets & Local Environment Discipline (Mandatory)
- The [`.env`](.env.example) file at the workspace root is **strictly for local development only** and must never be committed.
- Never log plain-text API keys, MotherDuck tokens, DB credentials, or `LAKE_S3_*` secrets.
- In production, secrets live in GitHub Actions (Environment `production` / repo secrets) and are injected into the self-hosted deploy job; never commit secrets or write them to a host `.env`.

### 4. Code Quality
- Prefer exact dependency pins in `requirements.txt` / `pyproject.toml`.
- Code files should stay under ~400–500 lines; split modules when approaching that limit.
- Ensure all files end with **exactly one single trailing newline**.
- Run `pytest` (or the project’s documented test command) before finalizing substantive changes.
- Keep Docker definitions at the repo root (`Dockerfile`, `docker-compose.yml`, `docker-compose.production.yml`); update [`.github/workflows/ci.yml`](.github/workflows/ci.yml) when compose/Dockerfile contracts change.
- Staging GHCR images publish on merge to `main`; production tags only via manual [Release](.github/workflows/release.yml) (semantic-release → GHCR → deploy on `self-hosted`). Do not auto-release on push.

---

## Repository Skills Index (`.agents/skills/`)

Operational procedures and deep runbooks live as progressive skills:

- **[dapp-data-plane](.agents/skills/dapp-data-plane/SKILL.md)**: Overall architecture, ownership boundary, ports (`8000`/`5432`), env contract overview, and pointers to sibling skills.
- **[dapp-vector-memory](.agents/skills/dapp-vector-memory/SKILL.md)**: pgvector VectorDB, `staging` / `embeddings` / `fact` / `episodic` / `state` / `config` schemas in `src/ai/vectordb/init/`, `/memory` ingest/embed/search/distill/episodic, durable `/state` KV, `/config/soul`, fresh re-ingest policy.
- **[dapp-mcp](.agents/skills/dapp-mcp/SKILL.md)**: MCP is **retired** (no `/mcp`); skill kept as a restore checklist.
- **[dapp-motherduck-olap](.agents/skills/dapp-motherduck-olap/SKILL.md)**: dlt OLAP pipelines, transform engine, `SOURCE_DATABASE_URL` vs `DATABASE_URL`, `/run/ingest` + `/run/transform` + `/run/export`.
- **[dapp-api-auth](.agents/skills/dapp-api-auth/SKILL.md)**: `X-API-Key` or Bearer auth, `/healthz` vs protected routes (`/memory`, `/run`, `/skills`, `/state`, `/config`, `/backup`, `/lake`), caller contract for n8n/CDB.
- **[dapp-skills](.agents/skills/dapp-skills/SKILL.md)**: File-based agent skills on volume `dapp_skills` (`SKILLS_ROOT`) or S3 (`SKILLS_BACKEND=s3`), authenticated `/skills` list/get/upsert/download/delete/search/reindex (`GET /skills/download?all=true`).
- **[dapp-private-lake](.agents/skills/dapp-private-lake/SKILL.md)**: Private lake zones (`warehouse/` / Hermes / `raw/`), `LAKE_S3_*`, `/lake` surface, Hermes/DAPP backups (`kind=hermes|vectordb|dapp`), MotherDuck Iceberg extension.
- **[dapp-ml-pipeline](.agents/skills/dapp-ml-pipeline/SKILL.md)**: ML under `src/ml/` is **retired** (no active use case); skill kept as a restore checklist.

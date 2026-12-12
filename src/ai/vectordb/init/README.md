# VectorDB memory bootstrap

Postgres on `dapp-db` has two databases:

| Database | Role |
|----------|------|
| `dapp` (`POSTGRES_DB`) | Reserved / empty for now |
| `memories` (`MEMORIES_DATABASE`) | All memory schemas (`staging`, `embeddings`, `fact`, `episodic`) |

Docker first-boot mounts this folder at `/docker-entrypoint-initdb.d`. Only **top-level** scripts run automatically:

| File | Role |
|------|------|
| [`00_create_memories_db.sh`](00_create_memories_db.sh) | `CREATE DATABASE memories`; apply [`memory/`](memory/) SQL there |
| [`memory/01_extensions_and_schemas.sql`](memory/01_extensions_and_schemas.sql) | `extensions` + memory schemas; drop unused `public` on `memories` |
| [`memory/02_memory_tables.sql`](memory/02_memory_tables.sql) | Staging / embeddings / fact / episodic tables |

**Alembic:** versioned upgrades under [`../alembic/`](../alembic/) use `DATABASE_URL` → **`memories`**. After Docker first boot: `./src/ai/vectordb/migrate.sh stamp head`. New changes → `revision` + `upgrade head`. Keep [`memory/`](memory/) aligned for fresh volumes.

Fresh store only — do **not** migrate Jager `m_*` data; re-ingest from sources. Local reset: `docker compose down -v && docker compose up -d`.

---

## Schema lineage

Memory follows a **distillion-style** pipeline. External content lands in staging, then fans out into retrieval vectors and LLM-derived knowledge layers.

```mermaid
flowchart TD
  sources["External sources\nNotion / Substack / LinkedIn / agents"]
  staging["staging\ncleaned + content_hash"]
  embeddings["embeddings\n768-dim vectors for RAG"]
  fact["fact\nstatic entity knowledge"]
  episodic["episodic\nevents / touchpoints"]

  sources -->|"CLI connectors or POST /memory/ingest"| staging
  staging -->|"embed pending rows"| embeddings
  staging -->|"POST /memory/distill OpenAI"| fact
  staging -->|"POST /memory/episodic OpenAI"| episodic
```

Callers should go through authenticated DAPP `/memory/*` APIs (not raw SQL from n8n). Agents use `POST /memory/ingest` → `staging.agent_memories`.

### 1. `staging`

Cleaned source text ready for embedding / distill / episodic.

### 2. `fact`

Static entity knowledge distilled from staging.

### 3. `episodic`

Events / touchpoints extracted from staging.

### 4. `embeddings`

768-dim vectors for RAG (branch from staging).

| Schema | Question it answers |
|--------|---------------------|
| `staging` | What cleaned source text do we have? |
| `embeddings` | What is *similar* to this query? |
| `fact` | What do we *know* about an entity? |
| `episodic` | What *happened*, and when? |

Connection (compose network): `postgresql://dapp:dapp@dapp-db:5432/memories`.

See also [dapp-vector-memory](../../../../.agents/skills/dapp-vector-memory/SKILL.md).

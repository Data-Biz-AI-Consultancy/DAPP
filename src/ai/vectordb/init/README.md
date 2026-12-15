# VectorDB memory bootstrap

Postgres on `dapp-db` has two databases:

| Database | Role |
|----------|------|
| `dapp` (`POSTGRES_DB`) | Reserved / empty for now |
| `memories` (`MEMORIES_DATABASE`) | Memory schemas (`staging`, `embeddings`, `fact`, `episodic`) + durable agent KV (`state`) + soul config (`config`) |

Docker first-boot mounts this folder at `/docker-entrypoint-initdb.d`. Only **top-level** scripts run automatically:

| File | Role |
|------|------|
| [`00_create_memories_db.sh`](00_create_memories_db.sh) | `CREATE DATABASE memories`; apply [`memory/`](memory/) SQL there |
| [`memory/01_extensions_and_schemas.sql`](memory/01_extensions_and_schemas.sql) | `extensions` + memory schemas; drop unused `public` on `memories` |
| [`memory/02_memory_tables.sql`](memory/02_memory_tables.sql) | Staging / embeddings / fact / episodic tables (+ `embeddings.skills` for `/skills/search`) |
| [`memory/03_state_tables.sql`](memory/03_state_tables.sql) | `state.agent_kv` durable agent working-memory KV |
| [`memory/04_config_tables.sql`](memory/04_config_tables.sql) | `config.soul` durable agent soul / system-prompt |

**Alembic:** versioned upgrades under [`../alembic/`](../alembic/) use `DATABASE_URL` → **`memories`**. After Docker first boot: `./src/ai/vectordb/migrate.sh stamp head`. New changes → `revision` + `upgrade head`. Keep [`memory/`](memory/) aligned for fresh volumes.

Fresh store only — do **not** migrate Jager `m_*` data; re-ingest from sources. Local reset: `docker compose down -v && docker compose up -d`.

---

## Schema lineage

Memory follows a **distillion-style** pipeline. External content lands in staging, then fans out into retrieval vectors and LLM-derived knowledge layers.

```mermaid
flowchart TD
  agents["AI agents / n8n"]
  staging["staging.agent_memories"]
  embeddings["embeddings.agent_memories"]
  fact["fact\nstatic entity knowledge"]
  episodic["episodic\nevents / touchpoints"]

  agents -->|"POST /memory/ingest"| staging
  staging -->|"embed pending rows"| embeddings
  staging -->|"POST /memory/distill OpenAI"| fact
  staging -->|"POST /memory/episodic OpenAI"| episodic
```

Callers should go through authenticated DAPP `/memory/*` APIs (not raw SQL from n8n). Staging is **`agent_memories` only** (legacy Notion/Substack/LinkedIn VectorDB tables removed).

### 1. `staging`

Cleaned agent text ready for embedding / distill / episodic (`staging.agent_memories`).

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

# VectorDB memory schemas

Bootstrap SQL for the DAPP pgvector database (`dapp-db`). Scripts run once on first volume create via `/docker-entrypoint-initdb.d`.

| File | Role |
|------|------|
| [`01_extensions_and_schemas.sql`](01_extensions_and_schemas.sql) | `extensions` (`pgcrypto`, `vector`); create `m_*` schemas; drop unused `public` |
| [`02_memory_tables.sql`](02_memory_tables.sql) | Tables for staging, embeddings, facts, episodic events |

**Alembic:** versioned upgrades live under [`../alembic/`](../alembic/) ([`../README.md`](../README.md)). Docker still uses this folder on first boot; after that, apply new revisions with `./src/ai/vectordb/migrate.sh upgrade head`. If the DB was created by Docker init only, run `./src/ai/vectordb/migrate.sh stamp head` once so Alembic matches the live schema.

Fresh store only — do **not** migrate Jager `m_*` data; re-ingest from sources.

---

## Schema lineage

Memory follows a **distillion-style** pipeline. External content lands in staging, then fans out into retrieval vectors and LLM-derived knowledge layers.

```mermaid
flowchart TD
  sources["External sources\nNotion / Substack / LinkedIn / ..."]
  staging["m_staging\ncleaned + content_hash"]
  embeddings["m_embeddings\n768-dim vectors for RAG"]
  fact["m_fact\nstatic entity knowledge"]
  episodic["m_episodic\nevents / touchpoints"]

  sources -->|"ingest + clean + hash"| staging
  staging -->|"embed pending rows"| embeddings
  staging -->|"LLM distill"| fact
  staging -->|"LLM event extract"| episodic
```

Callers should go through authenticated DAPP `/memory/*` APIs (not raw SQL from n8n long-term).

---

### 1. `m_staging`

**Role:** Canonical cleaned text ready for downstream jobs.

- One table per source family: `notion_pages`, `substack_posts`, `linkedin_posts`.
- Dedup key: SHA-256 `content_hash` (primary key).
- Holds `cleaned_content`, optional `executive_summary`, and `processed` for job cursors.
- **Upstream:** CLI staging scripts under [`../../connectors/`](../../connectors/) (no HTTP ingest trigger).
- **Downstream:** embeddings, fact distillation, episodic extraction.

### 2. `m_fact`

**Role:** Distilled **static** knowledge about entities (who/what is true).

- Table: `memory_facts` (`entity_name`, `entity_type`, `fact_details`, `source_table` / `source_id`, `confidence`).
- Produced by LLM fact extraction over staging content.
- **Upstream:** `m_staging` rows (and their source ids).
- **Downstream:** agents / digests that need durable profile facts (not similarity search).

### 3. `m_episodic`

**Role:** Time-bound **events** and touchpoints (what happened when).

- Table: `memory_events` (`event_name`, `event_description`, `event_timestamp`, `actors`, `outcome`, lineage to staging).
- Produced by LLM event extraction over staging content.
- **Upstream:** `m_staging` rows.
- **Downstream:** timelines, weekly reviews, context for generation — not the vector index.

### 4. `m_embeddings`

**Role:** Vector index for **similarity / RAG** retrieval.

- Parallel tables per source: `notion_pages`, `substack_posts`, `linkedin_posts`.
- Columns: `content`, `metadata` JSONB, `embedding extensions.vector(768)`, generated `source_id`.
- Built by embedding pending (or all) staging rows.
- **Upstream:** `m_staging` (text + ids in metadata).
- **Downstream:** `POST /memory/search` and retrieval workflows.

Embeddings are a **branch from staging**, sibling to fact/episodic — not a parent of them.

---

## Quick mental model

| Schema | Question it answers |
|--------|---------------------|
| `m_staging` | What cleaned source text do we have? |
| `m_embeddings` | What is *similar* to this query? |
| `m_fact` | What do we *know* about an entity? |
| `m_episodic` | What *happened*, and when? |

---

## Resetting locally

Init SQL does not re-run on an existing volume:

```bash
docker compose down -v && docker compose up -d
```

See also [dapp-vector-memory](../../.agents/skills/dapp-vector-memory/SKILL.md).

---
name: dapp-vector-memory
description: >-
  Use this skill when working on DAPP pgvector VectorDB: sql/init schemas (m_staging,
  m_embeddings, m_fact, m_episodic), memory FastAPI stubs under /memory, embedding
  dimensions, or the fresh re-ingest policy (no Jager m_* migration).
---

# DAPP Vector Memory (pgvector)

Dedicated VectorDB for Notion and other sources: staging → embeddings → distilled facts / episodic events. Owned entirely by DAPP; callers use authenticated `/memory/*` routes only.

## Fresh store policy

- Bootstrap from [`sql/init/`](../../../sql/init/) via Docker volume mount (`./sql/init` → `/docker-entrypoint-initdb.d`).
- **Do not migrate** Jager `m_*` data. Re-ingest from Notion and other sources into the empty store.
- Host port: `5434` → container `5432` (`dapp-db` in [`docker/docker-compose.yml`](../../../docker/docker-compose.yml)).
- Connection: `DATABASE_URL` (e.g. `postgresql://dapp:dapp@dapp-db:5432/dapp` inside the compose network).

## Schemas (`sql/init/`)

| File | Purpose |
|------|---------|
| [`01_extensions_and_schemas.sql`](../../../sql/init/01_extensions_and_schemas.sql) | `pgcrypto`/`vector` in schema `extensions`; memory schemas; **drops default `public`** |
| [`02_memory_tables.sql`](../../../sql/init/02_memory_tables.sql) | Staging / embedding / fact / episodic tables |

Init scripts run only on first volume create. To apply a fresh schema locally: `docker compose down -v` then `up` (destroys VectorDB data).

### Staging (`m_staging`)

Content ready for embedding (hash-keyed):

- `notion_pages`, `substack_posts`, `linkedin_posts` — `content_hash` PK, `cleaned_content`, `processed` flag

### Embeddings (`m_embeddings`)

768-dim vectors (HuggingFace-compatible):

- Parallel tables per source with `embedding extensions.vector(768)`, `metadata` JSONB, generated `source_id`

### Fact & episodic

- `m_fact.memory_facts` — distilled entity knowledge
- `m_episodic.memory_events` — event / touchpoint log

## Memory API (stubs)

Router: [`src/api/routes/memory.py`](../../../src/api/routes/memory.py), mounted at `/memory` with `X-API-Key` in [`src/api/main.py`](../../../src/api/main.py).

| Method | Path | Intended job |
|--------|------|----------------|
| `POST` | `/memory/ingest/{source}` | Pull/accept source → `m_staging` |
| `POST` | `/memory/embed` | Embed pending staging rows → `m_embeddings` |
| `POST` | `/memory/distill` | Write facts → `m_fact` |
| `POST` | `/memory/episodic` | Write events → `m_episodic` |
| `POST` | `/memory/search` | Similarity search over embeddings |

All currently return `status: not_implemented` stubs; schemas are ready for implementation.

### Search body shape

```json
{
  "query": "string",
  "sources": ["notion_pages", "substack_posts", "linkedin_posts"],
  "limit": 8
}
```

## Implementation notes

- Use `DATABASE_URL` for VectorDB access — **not** `SOURCE_DATABASE_URL` (that is ops Postgres for OLAP/ML stock). See [`src/utils/db.py`](../../../src/utils/db.py) comments: memory code should not reuse `get_db_engine()`’s default source preference.
- Keep schema changes in `sql/init/` and document them here + root [`AGENTS.md`](../../../AGENTS.md).
- Auth details: [dapp-api-auth](../dapp-api-auth/SKILL.md). Architecture overview: [dapp-data-plane](../dapp-data-plane/SKILL.md).

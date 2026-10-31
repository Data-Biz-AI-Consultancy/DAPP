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
- **Alembic** ([`sql/alembic/`](../../../sql/alembic/), [`sql/README.md`](../../../sql/README.md)): versioned VectorDB DDL via `DATABASE_URL` / `VECTOR_DATABASE_URL`. After Docker first boot, `./sql/migrate.sh stamp head`; new changes → `./sql/migrate.sh revision` + `upgrade head`. Keep `sql/init/` aligned for fresh volumes.
- **Do not migrate** Jager `m_*` data. Re-ingest from Notion and other sources into the empty store.
- Host port: `5434` → container `5432` (`dapp-db` in [`docker/docker-compose.yml`](../../../docker/docker-compose.yml)).
- Connection: `DATABASE_URL` (e.g. `postgresql://dapp:dapp@dapp-db:5432/dapp` inside the compose network).

## Schemas (`sql/init/`)

Lineage (staging → embeddings / fact / episodic): **[`sql/init/README.md`](../../../sql/init/README.md)**.

| File | Purpose |
|------|---------|
| [`01_extensions_and_schemas.sql`](../../../sql/init/01_extensions_and_schemas.sql) | `pgcrypto`/`vector` in schema `extensions`; memory schemas; **drops default `public`** |
| [`02_memory_tables.sql`](../../../sql/init/02_memory_tables.sql) | Staging / embedding / fact / episodic tables |

Init scripts run only on first volume create. To apply a fresh schema locally: `docker compose down -v` then `up` (destroys VectorDB data), or `./sql/migrate.sh upgrade head` on an empty database (no init mount).

## Memory pipelines (`src/memory/`)

AI/RAG jobs live under [`src/memory/`](../../../src/memory/) — **not** `src/olap/` / MotherDuck.

| Script | Role |
|--------|------|
| [`ingest_notion.py`](../../../src/memory/ingest_notion.py) | Ops `s_notion.pages` → VectorDB `m_staging.notion_pages` |
| [`ingest_substack.py`](../../../src/memory/ingest_substack.py) | Substack RSS → VectorDB `m_staging.substack_posts` |

## Memory API

Router: [`src/api/routes/memory.py`](../../../src/api/routes/memory.py), mounted at `/memory` with `X-API-Key`.

| Method | Path | Status |
|--------|------|--------|
| `POST` | `/memory/ingest/notion` | Implemented → `m_staging.notion_pages` |
| `POST` | `/memory/ingest/substack` | Implemented → `m_staging.substack_posts` |
| `POST` | `/memory/ingest/{source}` | Other sources still stubbed |
| `POST` | `/memory/embed` | Stub → `m_embeddings` |
| `POST` | `/memory/distill` | Stub → `m_fact` |
| `POST` | `/memory/episodic` | Stub → `m_episodic` |
| `POST` | `/memory/search` | Stub similarity search |

### Search body shape

```json
{
  "query": "string",
  "sources": ["notion_pages", "substack_posts", "linkedin_posts"],
  "limit": 8
}
```

## Implementation notes

- Use `get_vector_db_engine()` (`DATABASE_URL` / `VECTOR_DATABASE_URL`) for VectorDB — **not** `get_db_engine()` / `SOURCE_DATABASE_URL` (ops Postgres).
- Keep schema changes in Alembic revisions under `sql/alembic/versions/`, mirror bootstrap in `sql/init/` for Docker first-boot, and document here + root [`AGENTS.md`](../../../AGENTS.md).
- Auth details: [dapp-api-auth](../dapp-api-auth/SKILL.md). Architecture overview: [dapp-data-plane](../dapp-data-plane/SKILL.md).

---
name: dapp-vector-memory
description: >-
  Use this skill when working on DAPP pgvector VectorDB: db/init schemas (m_staging,
  m_embeddings, m_fact, m_episodic), memory FastAPI stubs under /memory, embedding
  dimensions, or the fresh re-ingest policy (no Jager m_* migration).
---

# DAPP Vector Memory (pgvector)

Dedicated VectorDB for Notion and other sources: staging → embeddings → distilled facts / episodic events. Owned entirely by DAPP; callers use authenticated `/memory/*` routes only.

## Fresh store policy

- Bootstrap from [`db/init/`](../../../db/init/) via Docker volume mount (`./db/init` → `/docker-entrypoint-initdb.d`).
- **Alembic** ([`db/alembic/`](../../../db/alembic/), [`db/README.md`](../../../db/README.md)): versioned VectorDB DDL via `DATABASE_URL` / `VECTOR_DATABASE_URL`. After Docker first boot, `./db/migrate.sh stamp head`; new changes → `./db/migrate.sh revision` + `upgrade head`. Keep `db/init/` aligned for fresh volumes.
- **Do not migrate** Jager `m_*` data. Re-ingest from Notion and other sources into the empty store.
- Host port: `5434` → container `5432` (`dapp-db` in [`docker/docker-compose.yml`](../../../docker/docker-compose.yml)).
- Connection: `DATABASE_URL` (e.g. `postgresql://dapp:dapp@dapp-db:5432/dapp` inside the compose network).

## Schemas (`db/init/`)

Lineage (staging → embeddings / fact / episodic): **[`db/init/README.md`](../../../db/init/README.md)**.

| File | Purpose |
|------|---------|
| [`01_extensions_and_schemas.sql`](../../../db/init/01_extensions_and_schemas.sql) | `pgcrypto`/`vector` in schema `extensions`; memory schemas; **drops default `public`** |
| [`02_memory_tables.sql`](../../../db/init/02_memory_tables.sql) | Staging / embedding / fact / episodic tables |

Init scripts run only on first volume create. To apply a fresh schema locally: `docker compose down -v` then `up` (destroys VectorDB data), or `./db/migrate.sh upgrade head` on an empty database (no init mount).

## Source → staging (`src/ai/connectors/`)

Writers into VectorDB `m_staging` live under [`src/ai/connectors/`](../../../src/ai/connectors/) — **not** `src/olap/` / MotherDuck.

| Script | Role |
|--------|------|
| [`ingest_notion_vectordb.py`](../../../src/ai/connectors/ingest_notion_vectordb.py) | Ops `s_notion.pages` → `m_staging.notion_pages` |
| [`ingest_substack.py`](../../../src/ai/connectors/ingest_substack.py) | Substack RSS → `m_staging.substack_posts` |

## Memory API

Router: [`src/api/routes/memory.py`](../../../src/api/routes/memory.py), mounted at `/memory` with `X-API-Key`.
Prefer connectors routes for staging; `/memory/ingest/{source}` remains a thin alias.

| Method | Path | Status |
|--------|------|--------|
| `POST` | `/run/connectors/ingest_notion_vectordb` | Implemented → `m_staging.notion_pages` |
| `POST` | `/run/connectors/ingest_substack` | Implemented → `m_staging.substack_posts` |
| `POST` | `/memory/ingest/notion` / `/substack` | Alias → same connector scripts |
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
- Keep schema changes in Alembic revisions under `db/alembic/versions/`, mirror bootstrap in `db/init/` for Docker first-boot, and document here + root [`AGENTS.md`](../../../AGENTS.md).
- Auth details: [dapp-api-auth](../dapp-api-auth/SKILL.md). Architecture overview: [dapp-data-plane](../dapp-data-plane/SKILL.md).

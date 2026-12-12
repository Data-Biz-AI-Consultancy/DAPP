---
name: dapp-vector-memory
description: >-
  Use this skill when working on DAPP pgvector VectorDB: src/ai/vectordb/init schemas (staging,
  embeddings, fact, episodic), /memory embed and search, embedding
  dimensions, or the fresh re-ingest policy (no Jager m_* migration).
---

# DAPP Vector Memory (pgvector)

Dedicated VectorDB for Notion and other sources: staging → embeddings → distilled facts / episodic events. Owned entirely by DAPP; callers use authenticated `/memory/*` routes only.

## Fresh store policy

- Bootstrap from [`src/ai/vectordb/init/`](../../../src/ai/vectordb/init/) via Docker volume mount (`./src/ai/vectordb/init` → `/docker-entrypoint-initdb.d`).
- Databases on `dapp-db`: **`dapp`** (`POSTGRES_DB`, empty for now) and **`memories`** (all memory schemas). Init script [`00_create_memories_db.sh`](../../../src/ai/vectordb/init/00_create_memories_db.sh) creates `memories` and applies [`memory/`](../../../src/ai/vectordb/init/memory/) SQL there.
- **Alembic** ([`src/ai/vectordb/alembic/`](../../../src/ai/vectordb/alembic/), [`src/ai/vectordb/README.md`](../../../src/ai/vectordb/README.md)): versioned DDL via `DATABASE_URL` / `VECTOR_DATABASE_URL` pointing at **`memories`**. After Docker first boot, `./src/ai/vectordb/migrate.sh stamp head`; new changes → `revision` + `upgrade head`. Keep `init/memory/` aligned for fresh volumes.
- **Do not migrate** Jager `m_*` data. Re-ingest from Notion and other sources into the empty store.
- Host port: `5432` → container `5432` (`dapp-db` in [`docker-compose.yml`](../../../docker-compose.yml)).
- Connection: `DATABASE_URL` (e.g. `postgresql://dapp:dapp@dapp-db:5432/memories` inside the compose network).

## Schemas (database `memories`)

Lineage (staging → embeddings / fact / episodic): **[`src/ai/vectordb/init/README.md`](../../../src/ai/vectordb/init/README.md)**.

| File | Purpose |
|------|---------|
| [`00_create_memories_db.sh`](../../../src/ai/vectordb/init/00_create_memories_db.sh) | Create `memories`; apply `memory/*.sql` |
| [`memory/01_extensions_and_schemas.sql`](../../../src/ai/vectordb/init/memory/01_extensions_and_schemas.sql) | `pgcrypto`/`vector` in `extensions`; memory schemas; **drops default `public` on `memories`** |
| [`memory/02_memory_tables.sql`](../../../src/ai/vectordb/init/memory/02_memory_tables.sql) | Staging / embedding / fact / episodic tables |

Init scripts run only on first volume create. To apply a fresh schema locally: `docker compose down -v` then `up` (destroys VectorDB data), or `./src/ai/vectordb/migrate.sh upgrade head` on an empty database (no init mount).

## Source → staging (`src/ai/connectors/`)

Writers into VectorDB `staging` live under [`src/ai/connectors/`](../../../src/ai/connectors/) — **not** `src/olap/` / MotherDuck. Run as CLI (cwd=`src/`); there is **no** HTTP trigger for connectors (removed like MCP).

| Script | Role |
|--------|------|
| [`notion/vectordb.py`](../../../src/ai/connectors/notion/vectordb.py) | Ops `s_notion.pages` → `staging.notion_pages` |
| [`substack.py`](../../../src/ai/connectors/substack.py) | Substack RSS → `staging.substack_posts` |

## Memory API

Router: [`src/api/routes/memory.py`](../../../src/api/routes/memory.py), mounted at `/memory` with `X-API-Key`.

| Method | Path | Status |
|--------|------|--------|
| `POST` | `/memory/embed` | Implemented → `embeddings` (local all-mpnet-base-v2, 768-d) |
| `POST` | `/memory/distill` | Stub → `fact` |
| `POST` | `/memory/episodic` | Stub → `episodic` |
| `POST` | `/memory/search` | Implemented cosine search over `embeddings` |

### Search body shape

```json
{
  "query": "string",
  "sources": ["notion_pages", "substack_posts", "linkedin_posts"],
  "limit": 8
}
```

## Implementation notes

- Use `get_vector_db_engine()` (`DATABASE_URL` / `VECTOR_DATABASE_URL`) for VectorDB — **not** `get_source_db_engine()` / `SOURCE_DATABASE_URL` (ops Postgres).
- Embedder: [`src/ai/memory/embeddings.py`](../../../src/ai/memory/embeddings.py) lazy-loads `EMBEDDING_MODEL` (default `sentence-transformers/all-mpnet-base-v2`) on CPU. Idle unload is `EMBEDDING_IDLE_UNLOAD_SEC` (default 900; `0` keeps the model warm). Batch size 16, `TORCH_NUM_THREADS` default 4, row budget `EMBEDDING_MAX_ROWS` (default 200). Tests mock the embedder so CI does not download weights.
- Memory is HTTP-only (`/memory/*`); MCP is retired ([dapp-mcp](../dapp-mcp/SKILL.md)).
- Keep schema changes in Alembic revisions under `src/ai/vectordb/alembic/versions/`, mirror bootstrap in `src/ai/vectordb/init/` for Docker first-boot, and document here + root [`AGENTS.md`](../../../AGENTS.md).
- Auth details: [dapp-api-auth](../dapp-api-auth/SKILL.md). Architecture overview: [dapp-data-plane](../dapp-data-plane/SKILL.md).

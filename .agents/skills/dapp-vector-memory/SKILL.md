---
name: dapp-vector-memory
description: >-
  Use this skill when working on DAPP pgvector VectorDB: src/ai/vectordb/init schemas (staging,
  embeddings, fact, episodic, state, config), /memory ingest embed search distill episodic, durable
  /state KV, /config/soul, embedding dimensions, or the fresh re-ingest policy (no Jager m_* migration).
---

# DAPP Vector Memory (pgvector)

Dedicated VectorDB for Notion, agent HTTP ingest, and other sources: staging → embeddings → distilled facts / episodic events. The same `memories` database also hosts durable agent KV (`state.agent_kv` via authenticated `/state/*`) and agent soul config (`config.soul` via authenticated `/config/soul`). Owned entirely by DAPP; memory callers use `/memory/*` only.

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
| [`memory/01_extensions_and_schemas.sql`](../../../src/ai/vectordb/init/memory/01_extensions_and_schemas.sql) | `pgcrypto`/`vector` in `extensions`; memory + `state` + `config` schemas; **drops default `public` on `memories`** |
| [`memory/02_memory_tables.sql`](../../../src/ai/vectordb/init/memory/02_memory_tables.sql) | Staging / embedding / fact / episodic tables (+ `embeddings.skills` for skill search) |
| [`memory/03_state_tables.sql`](../../../src/ai/vectordb/init/memory/03_state_tables.sql) | `state.agent_kv` durable agent working-memory KV (`/state`) |
| [`memory/04_config_tables.sql`](../../../src/ai/vectordb/init/memory/04_config_tables.sql) | `config.soul` durable agent soul / system-prompt (`/config/soul`) |

Init scripts run only on first volume create. To apply a fresh schema locally: `docker compose down -v` then `up` (destroys VectorDB data), or `./src/ai/vectordb/migrate.sh upgrade head` on an empty database (no init mount).

## Source → staging

| Path | Role |
|------|------|
| `POST /memory/ingest` | Agents / n8n → `staging.agent_memories` (+ optional embed) |

Allowlisted sources (`MEMORY_SOURCES`): `agent_memories` only. Legacy `notion_pages` / `substack_posts` / `linkedin_posts` staging tables were removed (`0003_drop_legacy_memory_sources`). Notion/Substack CLI connectors under [`src/ai/connectors/`](../../../src/ai/connectors/) no longer write into VectorDB staging until rewired.

`embeddings.skills` indexes installed skill packages for `GET /skills/search` only — it is **not** in `MEMORY_SOURCES` and is never queried by `/memory/search`. See [dapp-skills](../dapp-skills/SKILL.md).

## Memory API

Router: [`src/api/routes/memory.py`](../../../src/api/routes/memory.py), mounted at `/memory` with `X-API-Key`.

| Method | Path | Status |
|--------|------|--------|
| `POST` | `/memory/ingest` | Agent write → `staging`/`embeddings.agent_memories` |
| `POST` | `/memory/embed` | Pending staging → `embeddings` (local all-mpnet-base-v2, 768-d) |
| `POST` | `/memory/distill` | OpenAI → `fact.memory_facts` (`OPENAI_API_KEY`) |
| `POST` | `/memory/episodic` | OpenAI → `episodic.memory_events` (`OPENAI_API_KEY`) |
| `GET` | `/memory/search` | Cosine search over `embeddings` (`?query=&sources=&limit=`) |
| `GET` | `/memory/export` | Streaming dump of facts/events/staging/embeddings (`?format=jsonl|csv&tables=…`) |

### Ingest body shape

```json
{
  "ingested_by": "ricc",
  "ingested_by_name": "Ricc the AI CTO",
  "items": [{"content": "string", "title": "optional", "category": "optional", "id": "optional", "metadata": {}}],
  "embed": true
}
```

`ingested_by` / `ingested_by_name` are required (request-level; optional per-item override). Stored as NOT NULL columns on `staging.agent_memories` and copied into embedding metadata.

### Search query shape

```
GET /memory/search?query=string&sources=agent_memories&limit=8
```

### Export query shape

```
GET /memory/export?format=jsonl&tables=facts,events,staging,embeddings
```

- Aliases: `facts` → `fact.memory_facts`, `events` → `episodic.memory_events`, `staging` → `staging.agent_memories`, `embeddings` → `embeddings.agent_memories` (default: all four).
- **JSONL** (default, preferred for multi-table): one NDJSON line per row as `{"table":"<alias>","row":{...}}`. Embedding vectors are float arrays in `row.embedding`.
- **CSV**: `facts` / `events` only (sections `# table=<alias>` then header + rows). Selecting `staging` or `embeddings` with `format=csv` → HTTP 400; use `jsonl`.
- Implementation: [`src/ai/memory/export.py`](../../../src/ai/memory/export.py) streams via server-side cursor (`yield_per`) on `get_vector_db_engine()`.

## Config (soul)

Router: [`src/api/routes/config.py`](../../../src/api/routes/config.py), store: [`src/ai/config/`](../../../src/ai/config/). Table: `config.soul` (`instance_id` PK, `payload` jsonb, `updated_at`).

| Method | Path | Notes |
|--------|------|--------|
| `GET` | `/config/soul` | Fetch soul; optional `?instance_id=` (default `HERMES_INSTANCE_ID` or `default`); 404 if unset |
| `PUT` | `/config/soul` | Upsert; required `system_prompt`; optional `persona` / `routing` / `metadata` objects; ~256 KiB cap |

Export-phase backup (`POST /backup/create`) includes `soul.json` in the lake `kind=dapp` archive. Server restore is out of scope.

## Implementation notes

- Use `get_vector_db_engine()` (`DATABASE_URL` / `VECTOR_DATABASE_URL`) for VectorDB — **not** `get_source_db_engine()` / `SOURCE_DATABASE_URL` (ops Postgres).
- Embedder: [`src/ai/memory/embeddings.py`](../../../src/ai/memory/embeddings.py) lazy-loads `EMBEDDING_MODEL` (default `sentence-transformers/all-mpnet-base-v2`) on CPU. Idle unload is `EMBEDDING_IDLE_UNLOAD_SEC` (default 900; `0` keeps the model warm). Batch size 16, `TORCH_NUM_THREADS` default 4, row budget `EMBEDDING_MAX_ROWS` (default 200). Tests mock the embedder so CI does not download weights.
- Distill/episodic: [`src/ai/memory/llm.py`](../../../src/ai/memory/llm.py) + OpenAI (`OPENAI_API_KEY`, optional `OPENAI_MODEL=gpt-4o-mini`). Missing key → HTTP 503.
- Memory is HTTP-only (`/memory/*`); MCP is retired ([dapp-mcp](../dapp-mcp/SKILL.md)).
- Keep schema changes in Alembic revisions under `src/ai/vectordb/alembic/versions/` (`0005_embeddings_skills` → skill search index; `0006_state_agent_kv` → `state.agent_kv`; `0007_config_soul` → `config.soul`), mirror bootstrap in `src/ai/vectordb/init/` for Docker first-boot, and document here + root [`AGENTS.md`](../../../AGENTS.md).
- Auth details: [dapp-api-auth](../dapp-api-auth/SKILL.md). Architecture overview: [dapp-data-plane](../dapp-data-plane/SKILL.md).

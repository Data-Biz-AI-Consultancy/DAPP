# DAPP VectorDB schema (`src/ai/vectordb/`)

Schema assets for the DAPP pgvector Postgres (`dapp-db`), colocated under `src/ai/`
with memory + CLI staging scripts. This is **DDL / migrations**, not runtime connection
helpers — those live in [`../../utils/db_clients.py`](../../utils/db_clients.py).

| Path | Role |
|------|------|
| [`init/`](init/) | First-boot bootstrap mounted into Docker (`/docker-entrypoint-initdb.d`) |
| [`alembic.ini`](alembic.ini) + [`alembic/`](alembic/) | Versioned migrations for existing VectorDB volumes |
| [`migrate.sh`](migrate.sh) | Convenience wrapper around Alembic |

Connection for migrations: `DATABASE_URL` or `VECTOR_DATABASE_URL` — **not** `SOURCE_DATABASE_URL` (ops Postgres).

## Init SQL vs Alembic

- **New Docker volume:** [`init/00_create_memories_db.sh`](init/00_create_memories_db.sh) creates database `memories` (keeps `dapp` empty) and applies [`init/memory/`](init/memory/) SQL (`agent_memories`, `embeddings.skills`, `state.agent_kv`, `config.soul`). Alembic head is linear through [`0005`](alembic/versions/0005_embeddings_skills.py) (skill search index), [`0006`](alembic/versions/0006_state_agent_kv.py) (durable `/state` KV), and [`0007`](alembic/versions/0007_config_soul.py) (`config.soul`). Earlier: [`0001`](alembic/versions/0001_vector_memory_bootstrap.py) bootstrap, [`0002`](alembic/versions/0002_agent_memories.py), [`0003`](alembic/versions/0003_drop_legacy_memory_sources.py) drops legacy Notion/Substack/LinkedIn VectorDB tables, [`0004`](alembic/versions/0004_agent_memories_ingested_by.py) ingest attribution.
- **Existing DB after Docker first boot:** stamp Alembic without re-running DDL:

  ```bash
  ./src/ai/vectordb/migrate.sh stamp head
  ```

- **Schema changes going forward:** add a new revision under [`alembic/versions/`](alembic/versions/), keep [`init/`](init/) in sync for fresh volumes, and run upgrades on deployed databases.

## Commands

From repo root:

```bash
chmod +x src/ai/vectordb/migrate.sh   # once
./src/ai/vectordb/migrate.sh upgrade head
./src/ai/vectordb/migrate.sh revision -m "describe change"
./src/ai/vectordb/migrate.sh current
./src/ai/vectordb/migrate.sh history
```

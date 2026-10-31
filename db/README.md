# DAPP VectorDB (`db/`)

Schema assets for the DAPP pgvector Postgres (`dapp-db`).

| Path | Role |
|------|------|
| [`init/`](init/) | First-boot bootstrap mounted into Docker (`/docker-entrypoint-initdb.d`) |
| [`alembic.ini`](alembic.ini) + [`alembic/`](alembic/) | Versioned migrations for existing VectorDB volumes |
| [`migrate.sh`](migrate.sh) | Convenience wrapper around Alembic |

Connection: `DATABASE_URL` or `VECTOR_DATABASE_URL` — **not** `SOURCE_DATABASE_URL` (ops Postgres).

## Init SQL vs Alembic

- **New Docker volume:** [`init/`](init/) scripts run once and create the memory schemas. Alembic’s initial revision [`0001_vector_memory`](alembic/versions/0001_vector_memory_bootstrap.py) applies the same SQL for non-Docker or manual installs.
- **Existing DB after Docker first boot:** schema already matches `0001`; stamp Alembic without re-running DDL:

  ```bash
  ./db/migrate.sh stamp head
  ```

- **Schema changes going forward:** add a new revision under [`alembic/versions/`](alembic/versions/), keep [`init/`](init/) in sync for fresh volumes, and run upgrades on deployed databases.

## Commands

From repo root (defaults `DATABASE_URL` to `postgresql://dapp:dapp@localhost:5434/dapp` when unset):

```bash
chmod +x db/migrate.sh   # once
./db/migrate.sh upgrade head
./db/migrate.sh revision -m "describe change"
./db/migrate.sh current
./db/migrate.sh history
```

Equivalent without the wrapper (from `db/`):

```bash
cd db
export DATABASE_URL=postgresql://dapp:dapp@localhost:5434/dapp
alembic -c alembic.ini upgrade head
```

See [init/README.md](init/README.md) for schema lineage and [dapp-vector-memory](../.agents/skills/dapp-vector-memory/SKILL.md).

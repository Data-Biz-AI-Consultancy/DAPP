# DAPP pgvector memories (`src/ai/vectordb/`)

DAPP is the private brain for any AI. Open source. Runs on your machine. This directory holds the pgvector schema for that brain’s memories. Callers never share `DATABASE_URL`; they use `/memory` HTTP.

Dedicated pgvector Postgres (`dapp-db`, database `dapp`) for `/memory` ingest,
search, and export. This is **new** schema for the current HTTP contract — not a
revival of the retired Alembic tree (skills / state / soul stay on the lake).
`public` is dropped; `vector` lives in schema `memories`.

| Path | Role |
|------|------|
| [`schema.py`](schema.py) | Idempotent DDL: schema `memories`, table `memories.agent_memories` with UUID `id`, required `title` / `taxonomy` / `embedding`, free-form `category`, optional JSONB `ontology_concepts`, and CoALA `taxonomy` CHECK; drops `public` |
| [`bootstrap.py`](bootstrap.py) | `ensure_schema()` on API start / first store use; recreates the table when `id`/`title`/`taxonomy`/`embedding` are stale; additive `ADD COLUMN IF NOT EXISTS ontology_concepts`; drops leftover staging/embeddings/fact/episodic/`public` |
| [`init/00_create_memories_db.sh`](init/00_create_memories_db.sh) | Docker first-boot: schema `memories` + `vector` on database `dapp`; drops `public` |

Connection: `DATABASE_URL` or `VECTOR_DATABASE_URL` — **not** `SOURCE_DATABASE_URL`.

**Shipped:** CoALA `taxonomy` (`episodic` | `semantic` | `procedural` | `sensory`)
is a required API/schema field. `category` is optional free-form.
`ontology_concepts` is optional JSONB for memory tags.

**Planned NEXT:** DIKW columns (`dikw`, `derived_from`) on `memories.agent_memories`.
They are not in this schema yet.

**Planned LATER:** hierarchical taxonomy (domains, topics, tags) as a separate organizer
for memories and artifacts. It is not in this schema.

Tests: default pytest is in-process (`MEMORY_BACKEND=memory`). Live bootstrap/store tests need `DAPP_TEST_DATABASE_URL`; CI sets that against `pgvector/pgvector:1.0.0-pg15`.

See [.agents/skills/dapp-vector-memory/SKILL.md](../../../.agents/skills/dapp-vector-memory/SKILL.md).

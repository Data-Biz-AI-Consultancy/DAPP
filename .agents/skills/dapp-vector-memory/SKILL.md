---
name: dapp-vector-memory
description: >-
  Use this skill when working on DAPP pgvector memories: dedicated dapp-db,
  DATABASE_URL / VECTOR_DATABASE_URL, MEMORY_BACKEND=postgres, /memory ingest
  search export, HNSW cosine search, schema bootstrap, or fresh re-ingest
  (no historical migrate).
---

# DAPP Vector Memory (pgvector)

DAPP is the private brain for any AI. This runbook covers that brain’s pgvector memory store.

Hermes **memories** are centralized in dedicated pgvector Postgres (`dapp-db`,
database `dapp`, schema `memories`). Skills, durable `/state` KV, and `/config/soul`
stay on the lake — see [dapp-lake-memory](../dapp-lake-memory/SKILL.md). Callers use
HTTP + `DAPP_API_KEY` only; never share `DATABASE_URL` with n8n/CDB.

## Fresh store policy

- Do **not** migrate historical `m_*` rows or retired VectorDB volumes.
- If a leftover volume still has retired schemas (`staging` / `embeddings` / `fact` /
  `episodic`) or `public`, API bootstrap drops those after creating
  `memories.agent_memories`. Leftover `caller_id` / `cleaned_content` columns
  or retired `taxonomy` labels (`fact` / `event`) recreate the table
  (fresh re-ingest). A leftover table whose `id` is not UUID, or whose
  `title` / `taxonomy` / `embedding` are nullable, is also recreated.
- Re-ingest via `POST /memory/ingest` (always embeds).
- Pin `pgvector/pgvector:1.0.0-pg15` so existing PG15 volumes start. PG16 cannot
  open a PG15 data directory.
- Schema is **new** for the current HTTP contract. Keep the idempotent bootstrap;
  do not revive the retired Alembic tree (skills/state/soul tables, dual init+Alembic).
- Bootstrap: Docker first-boot [`00_create_memories_db.sh`](../../../src/ai/vectordb/init/00_create_memories_db.sh)
  creates schema `memories` + `vector` on database `dapp` and drops `public`. API
  [`ensure_schema()`](../../../src/ai/vectordb/bootstrap.py) applies
  [`schema.py`](../../../src/ai/vectordb/schema.py) on startup / first store use.

## Connection

| Variable | Role |
|----------|------|
| `MEMORY_BACKEND` | Default `postgres`. `memory` = in-process tests only. |
| `DATABASE_URL` / `VECTOR_DATABASE_URL` | Database `dapp` (`postgresql://dapp:…@dapp-db:5432/dapp`). Never `SOURCE_DATABASE_URL`. |
| `POSTGRES_*` | `dapp-db` compose credentials; `POSTGRES_DB=dapp`. |
| `HERMES_INSTANCE_ID` | Row scope (`instance_id` on `memories.agent_memories`; default `default`). |

Engine: [`get_vector_db_engine()`](../../../src/utils/db_clients.py). Store: [`src/ai/memory/pg_store.py`](../../../src/ai/memory/pg_store.py).

## Schema (database `dapp`)

| Object | Role |
|--------|------|
| schema `memories` | Hermes memory plane and `vector` extension. `public` is dropped. |
| `memories.agent_memories` | One row per `/memory/ingest` item: UUID `id`, required `title`, `content`, `category`, `taxonomy`, `metadata`, optional `ontology_concepts`, `ingested_by`, `ingested_by_name`, required 768-d `embedding`. PK `(instance_id, id)`. If ingest omits `id`, DAPP generates a UUID. |
| `category` | Optional free-form agent label (max 255). Search accepts `category=` to filter. |
| `taxonomy` | Required CoALA cognitive type: `episodic` (what happened), `semantic` (what is true), `procedural` (how to act), `sensory` (raw incoming data). Case-insensitive on ingest. Search accepts `taxonomy=` to filter. Shipped API detail. |
| `ontology_concepts` | Optional JSONB list of concept tags (max 20). Annotate mode keeps unknown tags. Search accepts `concept=` to filter; response adds top-level `grounding`. Additive column (`ADD COLUMN IF NOT EXISTS`); existing rows survive. |

**Shipped:** ontology tags and search grounding via [dapp-ontology](../dapp-ontology/SKILL.md). Knowledge Explorer clusters stored embeddings into domains; types come from `ontology_concepts` or `category`. Face serves that map at `/face`. **Planned NEXT:** DIKW Private Brain. Running memories start as Data. Curation or distillation writes derived Information, Knowledge, and Wisdom records that cite their sources. Source rows stay at their original level. The knowledge graph shows Knowledge. CoALA `taxonomy`, `category`, `ontology_concepts`, and planned hierarchical taxonomy stay separate organizers. Soul stays identity; Wisdom is curated Knowledge. Do not add `dikw` or `derived_from` columns, a promote route, or Face DIKW layers until DIKW ships. Keep retired `/memory/distill` removed; a future promote route uses a new path. **Planned LATER:** hierarchical taxonomy (domains, topics, tags) organizing memories and artifacts. Keep the shipped CoALA `taxonomy` field as-is; the hierarchical organizer is a separate planned feature.

Embedder stays local (`all-mpnet-base-v2`, 768-d). Search uses pgvector `<=>` cosine
(`score = 1 - distance`). Skills search is **not** this index — lake
`skills/_embeddings/`.

## Memory API

Router: [`src/api/routes/memory.py`](../../../src/api/routes/memory.py) (`X-API-Key`).

| Method | Path | Role |
|--------|------|------|
| `POST` | `/memory/ingest` | Upsert `memories.agent_memories`; always writes the 768-d embedding; optional `ontology_concepts` |
| `GET` | `/memory/search` | pgvector cosine over `memories.agent_memories`; optional `category`, `taxonomy`, and `concept` filters; top-level `grounding` |
| `GET` | `/memory/export` | Stream dump of `memories` (`format=jsonl|csv`), including `ontology_concepts` |
| `GET` | `/memory/knowledge-map` | Explorer map of embedding clusters, types, and memories. No embeddings in the response |
| `GET` | `/memory/{id}` | One memory for the Face side panel. No embedding |
| `GET` | `/memory/{id}/neighbors` | Cosine neighbors plus memories that share a concept tag |

Standalone `/memory/embed`, `/memory/distill`, and `/memory/episodic` stay **removed**.

Allowlisted sources (`MEMORY_SOURCES`): `agent_memories` only.

## Compose

| Service | Notes |
|---------|--------|
| `dapp-db` | `pgvector/pgvector:1.0.0-pg15`; local host `5432`; production internal-only |
| `dapp-api` | `depends_on` healthy `dapp-db`; lake remains boot-decoupled |

`/readyz` requires `LAKE_S3_*` **and** a reachable pgvector DB.

## Tests / CI

- Default `pytest` uses `MEMORY_BACKEND=memory` (in-process store).
- Live store/bootstrap tests run when `DAPP_TEST_DATABASE_URL` is set. [CI](../../../.github/workflows/ci.yml) and [Release](../../../.github/workflows/release.yml) start `pgvector/pgvector:1.0.0-pg15` and set that URL.
- Point `DAPP_TEST_DATABASE_URL` at a throwaway database only — live tests apply the init SQL, bootstrap, and delete `memories.agent_memories` rows.

## Related

- Ontology vocabulary / grounding: [dapp-ontology](../dapp-ontology/SKILL.md)
- Lake state/soul: [dapp-lake-memory](../dapp-lake-memory/SKILL.md)
- Auth: [dapp-api-auth](../dapp-api-auth/SKILL.md)
- Lake zones: [dapp-private-lake](../dapp-private-lake/SKILL.md)

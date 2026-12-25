# Memory plane (pgvector Hermes)

DAPP is the private brain for any AI. Open source. Runs on your machine. This plane is that brain’s memory: dedicated pgvector Postgres behind `/memory`. Callers use authenticated HTTP only.

Memories are centralized in dedicated pgvector Postgres (`DATABASE_URL`) as
`memories.agent_memories` on database `dapp`, aligned with `/memory/ingest`
(UUID `id`, required `title`, `content`, `category`, required `taxonomy`,
`metadata`, optional `ontology_concepts`, `ingested_by`, `ingested_by_name`,
required 768-d embedding, HNSW cosine). `category` is optional free-form.
`taxonomy` is required: `episodic` | `semantic` | `procedural` | `sensory`
(CoALA API detail). `ontology_concepts` is optional; annotate mode keeps unknown
tags. Search adds top-level `grounding`. Embedder:
local `sentence-transformers/all-mpnet-base-v2`.

**Shipped:** `POST /memory/ingest`, `GET /memory/search`, `GET /memory/export`,
`GET /memory/knowledge-map`, `GET /memory/{id}`, and `GET /memory/{id}/neighbors`
against this pgvector store, with private hosting. Face Knowledge Explorer at
`/face` reads that map. Ontology vocabulary lives on the lake via `/ontology/*` — see
[dapp-ontology](../../../.agents/skills/dapp-ontology/SKILL.md).

`MEMORY_BACKEND=memory` is the in-process test store.

See [dapp-vector-memory](../../../.agents/skills/dapp-vector-memory/SKILL.md) and
[dapp-lake-memory](../../../.agents/skills/dapp-lake-memory/SKILL.md).

**Planned NEXT:** DIKW Private Brain. Lake files and tables are Data.
Memories are Information. Knowledge is skills, ontology, and the knowledge
graph. Wisdom is curated Knowledge. There is no DIKW HTTP surface yet.

**Planned LATER:** hierarchical taxonomy (domains, topics, tags) organizing memories and
artifacts — a new organizer, separate from the shipped CoALA `taxonomy` field.

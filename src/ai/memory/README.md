# Memory plane (pgvector Hermes)

Memories are centralized in dedicated pgvector Postgres (`DATABASE_URL`) as
`memories.agent_memories` on database `dapp`, aligned with `/memory/ingest`
(UUID `id`, required `title`, `content`, `category`, required `taxonomy`,
`metadata`, `ingested_by`, `ingested_by_name`, required 768-d embedding, HNSW
cosine). `category` is optional free-form. `taxonomy` is required:
`episodic` | `semantic` | `procedural` | `sensory`. Embedder: local
`sentence-transformers/all-mpnet-base-v2`.

`MEMORY_BACKEND=memory` is the in-process test store.

See [dapp-vector-memory](../../../.agents/skills/dapp-vector-memory/SKILL.md) and
[dapp-lake-memory](../../../.agents/skills/dapp-lake-memory/SKILL.md).

**Planned:** ontology support.

# Memory plane (lake Hermes)

Agent memories persist under `hermes/{instance}/memories/` on the private lake.
Embedder: local `sentence-transformers/all-mpnet-base-v2` (768-d). Search ranks
embedding JSON objects in-process (cosine); `POST /lake/query` remains DuckDB SQL.

See [dapp-lake-memory](../../../.agents/skills/dapp-lake-memory/SKILL.md).

**Planned:** restore PG Vector for memories and similarity search.

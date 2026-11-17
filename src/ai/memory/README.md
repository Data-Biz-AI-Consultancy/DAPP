# AI / memory pipeline

Post-staging VectorDB jobs for **RAG / embeddings**. Distill and episodic
extraction stay stubs. This is **not** source connectors and **not** MotherDuck OLAP.

| Path | Role |
|------|------|
| [`embeddings.py`](embeddings.py) | Lazy `all-mpnet-base-v2` (768-d). Not loaded at boot. |
| [`embed_job.py`](embed_job.py) | Pending `m_staging` rows → `m_embeddings` |
| [`search.py`](search.py) | Cosine search (`<=>`) over `m_embeddings` |
| API | `POST /memory/embed`, `/search` (implemented); `/distill`, `/episodic` (stubs) |
| MCP | Same embed/search plus guarded SQL. See [dapp-mcp](../../../.agents/skills/dapp-mcp/SKILL.md). |

Source → `m_staging` writers live under [`../connectors/`](../connectors/)
(`POST /run/connectors/notion?mode=vectordb`, `/run/connectors/substack`).

VectorDB connection: `DATABASE_URL` / `VECTOR_DATABASE_URL` via `get_vector_db_engine()`.

## Pavilion defaults (DAPP-only, ~8 GB)

| Env | Default | Notes |
|-----|---------|--------|
| `EMBEDDING_MODEL` | `sentence-transformers/all-mpnet-base-v2` | Matches the 768-d columns |
| `EMBEDDING_DEVICE` | `cpu` | |
| `TORCH_NUM_THREADS` / `OMP_NUM_THREADS` | `4` | Leave cores for Postgres |
| `EMBEDDING_BATCH_SIZE` | `16` | Hard cap 16 |
| `EMBEDDING_MAX_ROWS` | `200` | Total rows per embed call (`EMBEDDING_ROW_LIMIT` is an alias) |
| `EMBEDDING_IDLE_UNLOAD_SEC` | `900` | `0` keeps the model loaded |
| `HF_HOME` | `/models/huggingface` in compose | Cache volume so rebuilds do not re-download |

The model is about 1.5–2.5 GB resident while loaded. Compose sets `mem_limit` to `DAPP_API_MEM_LIMIT` (default `4g`) on `dapp-api`. Overlapping embed jobs return `status: busy` instead of loading a second copy.

Tests mock the embedder. Do not download weights in CI.

Schema lineage: [`../vectordb/init/README.md`](../vectordb/init/README.md).

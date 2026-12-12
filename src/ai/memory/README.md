# AI / memory pipeline

Post-staging VectorDB jobs for **RAG / embeddings**, agent HTTP ingest, and
OpenAI distill / episodic extraction. This is **not** source connectors and
**not** MotherDuck OLAP.

| Path | Role |
|------|------|
| [`ingest.py`](ingest.py) | Agent HTTP ingest → `staging.agent_memories` (+ optional embed) |
| [`embeddings.py`](embeddings.py) | Lazy `all-mpnet-base-v2` (768-d). Not loaded at boot. |
| [`embed_job.py`](embed_job.py) | Pending `staging` rows → `embeddings` |
| [`search.py`](search.py) | Cosine search (`<=>`) over `embeddings` |
| [`llm.py`](llm.py) | OpenAI chat JSON helper (`OPENAI_API_KEY`) |
| [`distill.py`](distill.py) | Staging → `fact.memory_facts` |
| [`episodic.py`](episodic.py) | Staging → `episodic.memory_events` |
| API | `POST /memory/ingest`, `/embed`, `/search`, `/distill`, `/episodic` |

Source → `staging` writers for Notion / Substack live under [`../connectors/`](../connectors/)
(CLI only). Agents should use `POST /memory/ingest` instead.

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
| `OPENAI_API_KEY` | (required for distill/episodic) | Missing → HTTP 503 |
| `OPENAI_MODEL` | `gpt-4o-mini` | |

The model is about 1.5–2.5 GB resident while loaded. Compose sets `mem_limit` to `DAPP_API_MEM_LIMIT` (default `4g`) on `dapp-api`. Overlapping embed jobs return `status: busy` instead of loading a second copy.

Tests mock the embedder and OpenAI client. Do not download weights or call OpenAI in CI.

Schema lineage: [`../vectordb/init/README.md`](../vectordb/init/README.md).

# AI / memory pipeline

Post-staging VectorDB jobs for **RAG / embeddings / distilled memory** — **not**
source connectors and **not** MotherDuck OLAP.

| Path | Role |
|------|------|
| API | `POST /memory/embed`, `/distill`, `/episodic`, `/search` (stubs) |

Source → `m_staging` writers live under [`../connectors/`](../connectors/)
(`POST /run/connectors/ingest_notion_vectordb`, `/run/connectors/ingest_substack`).

VectorDB connection: `DATABASE_URL` / `VECTOR_DATABASE_URL` via `get_vector_db_engine()`.

Schema lineage: [`../../../db/init/README.md`](../../../db/init/README.md).

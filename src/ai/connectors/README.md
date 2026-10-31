# Source connectors

External sources for the AI path live here under **`connectors/`**. MotherDuck
analytics ingest stays under [`../../olap/data_ingestion/`](../../olap/data_ingestion/).

Triggered via authenticated HTTP: `POST /run/connectors/*` with `X-API-Key`.

## Pipelines

| Script | Route | Target |
|--------|-------|--------|
| `ingest_notion.py` | `POST /run/connectors/ingest_notion` | Notion API → ops `s_notion.*` |
| `ingest_notion_manual.py` | `POST /run/connectors/ingest_notion_manual` | Notion API → ops `s_manual.*` |
| `ingest_notion_vectordb.py` | `POST /run/connectors/ingest_notion_vectordb` | Ops `s_notion.pages` → VectorDB `m_staging.notion_pages` |
| `ingest_substack.py` | `POST /run/connectors/ingest_substack` | Substack RSS → VectorDB `m_staging.substack_posts` |

Post-staging VectorDB jobs (embed / distill / episodic / search) live under
[`../memory/`](../memory/) (`POST /memory/*`).

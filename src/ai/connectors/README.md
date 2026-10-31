# Source connectors

External sources for the AI path. MotherDuck analytics ingest stays under
[`../../olap/data_ingestion/`](../../olap/data_ingestion/).

Triggered via authenticated HTTP: `POST /run/connectors/*` with `X-API-Key`.

## Pipelines

| Module | Route | Target |
|--------|-------|--------|
| [`notion/`](notion/) (`ops`) | `POST /run/connectors/notion?mode=ops` | Notion API → ops `s_notion.*` |
| [`notion/`](notion/) (`manual`) | `POST /run/connectors/notion?mode=manual` | Notion API → ops `s_manual.*` |
| [`notion/`](notion/) (`vectordb`) | `POST /run/connectors/notion?mode=vectordb` | Ops `s_notion.pages` → VectorDB `m_staging.notion_pages` |
| [`substack.py`](substack.py) | `POST /run/connectors/substack` | Substack RSS → VectorDB `m_staging.substack_posts` |

CLI (cwd = `src/`):

```bash
python -m ai.connectors.notion ops [--full] [--lookback-days=7] [database_id]
python -m ai.connectors.notion manual
python -m ai.connectors.notion vectordb
python ai/connectors/substack.py
```

Legacy aliases: `/run/connectors/ingest_notion`, `…/ingest_notion_manual`,
`…/ingest_notion_vectordb`, `…/ingest_substack`.

Post-staging VectorDB jobs (embed / distill / episodic / search): [`../memory/`](../memory/).

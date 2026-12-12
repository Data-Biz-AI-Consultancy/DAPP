# Source connectors

CLI scripts that stage external sources for the AI path. MotherDuck analytics
ingest stays under [`../../olap/data_ingestion/`](../../olap/data_ingestion/).

There is **no** HTTP trigger for these scripts (connectors routes removed, same
policy as retired MCP). Run them locally or from ops automation with cwd=`src/`.

## Pipelines

| Module | CLI | Target |
|--------|-----|--------|
| [`notion/`](notion/) (`ops`) | `python -m ai.connectors.notion ops` | Notion API → ops `s_notion.*` |
| [`notion/`](notion/) (`manual`) | `python -m ai.connectors.notion manual` | Notion API → ops `s_manual.*` |
| [`notion/`](notion/) (`vectordb`) | `python -m ai.connectors.notion vectordb` | Ops `s_notion.pages` → VectorDB `m_staging.notion_pages` |
| [`substack.py`](substack.py) | `python ai/connectors/substack.py` | Substack RSS → VectorDB `m_staging.substack_posts` |

```bash
python -m ai.connectors.notion ops [--full] [--lookback-days=7] [database_id]
python -m ai.connectors.notion manual
python -m ai.connectors.notion vectordb
python ai/connectors/substack.py
```

Post-staging VectorDB jobs (embed / distill / episodic / search): [`../memory/`](../memory/).

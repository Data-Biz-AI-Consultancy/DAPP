# Source connectors

CLI scripts for ops Postgres / Notion landing. MotherDuck analytics ingest
stays under [`../../olap/data_ingestion/`](../../olap/data_ingestion/).

There is **no** HTTP trigger for these scripts. Run them locally or from ops
automation with cwd=`src/`.

## VectorDB note

VectorDB staging is **`staging.agent_memories` only** (via `POST /memory/ingest`).
Legacy `staging.notion_pages` / `substack_posts` / `linkedin_posts` tables were
removed. The Notion `vectordb` and Substack CLI writers below still target those
old table names and will fail until rewired to agent ingest or a new source.

## Pipelines

| Module | CLI | Target |
|--------|-----|--------|
| [`notion/`](notion/) (`ops`) | `python -m ai.connectors.notion ops` | Notion API → ops `s_notion.*` |
| [`notion/`](notion/) (`manual`) | `python -m ai.connectors.notion manual` | Notion API → ops `s_manual.*` |
| [`notion/`](notion/) (`vectordb`) | `python -m ai.connectors.notion vectordb` | **Broken** — old `staging.notion_pages` removed |
| [`substack.py`](substack.py) | `python ai/connectors/substack.py` | **Broken** — old `staging.substack_posts` removed |

```bash
python -m ai.connectors.notion ops [--full] [--lookback-days=7] [database_id]
python -m ai.connectors.notion manual
```

Agent memory + embed / distill / episodic / search: [`../memory/`](../memory/).

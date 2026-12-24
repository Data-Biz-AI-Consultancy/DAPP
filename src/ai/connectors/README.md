# Source connectors

DAPP is the private brain for any AI. Open source. Runs on your machine. Live memories go through `/memory` HTTP onto pgvector. These CLIs are ops landing helpers beside that brain, not the live memory store.

CLI scripts for ops Postgres / Notion landing. MotherDuck analytics ingest
stays under [`../../olap/data_ingestion/`](../../olap/data_ingestion/).

There is **no** HTTP trigger for these scripts. Run them locally or from ops
automation with cwd=`src/`.

## Memory note

Agent memories use **`POST /memory/ingest`** onto dedicated pgvector Postgres
(`DATABASE_URL`, `memories.agent_memories`). Search and export stay on
`GET /memory/search` and `GET /memory/export`. The Notion `vectordb` and
Substack CLI modes below are **retired** stubs (raise at runtime). Lake
`hermes/{instance}/memories/` is legacy park-only (`POST /backup` kind
`vectordb`), not the live memory store.

## Pipelines

| Module | CLI | Target |
|--------|-----|--------|
| [`notion/`](notion/) (`ops`) | `python -m ai.connectors.notion ops` | Notion API → ops `s_notion.*` |
| [`notion/`](notion/) (`manual`) | `python -m ai.connectors.notion manual` | Notion API → ops `s_manual.*` |
| [`notion/`](notion/) (`vectordb`) | `python -m ai.connectors.notion vectordb` | **Retired** — use `POST /memory/ingest` |
| [`substack.py`](substack.py) | `python ai/connectors/substack.py` | **Retired** — use `POST /memory/ingest` |

```bash
python -m ai.connectors.notion ops [--full] [--lookback-days=7] [database_id]
python -m ai.connectors.notion manual
```

Agent memory ingest / search / export: [`../memory/`](../memory/).

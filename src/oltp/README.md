# OLTP ingestion (Notion → ops Postgres)

Only **Notion** writers remain under OLTP. Everything else (Eurostat, WordPress, Yahoo, Buffer, …) is MotherDuck-oriented under [`../olap/data_ingestion/`](../olap/data_ingestion/).

Triggered via authenticated HTTP: `POST /run/oltp/*` with `X-API-Key`.

## Pipelines

| Script | Route | Target |
|--------|-------|--------|
| `ingest_notion.py` | `POST /run/oltp/ingest_notion` | `s_notion.*` |
| `ingest_notion_manual.py` | `POST /run/oltp/ingest_notion_manual` | `s_manual.*` |

Optional MotherDuck sync after Notion lands in Postgres: `POST /run/ingest_notion_md` / `POST /run/ingest_manual`.

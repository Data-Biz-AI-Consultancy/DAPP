# OLTP ingestion (ops Postgres)

Pipelines that write into **ops Postgres** via `SOURCE_DATABASE_URL` (Jager `jager` DB during cutover). Owned by DAPP; triggered only through authenticated HTTP:

`POST /run/oltp/*` with `X-API-Key`.

## Pipelines

| Script | Route | Target |
|--------|-------|--------|
| `ingest_notion.py` | `POST /run/oltp/ingest_notion` | `s_notion.*` |
| `ingest_notion_manual.py` | `POST /run/oltp/ingest_notion_manual` | `s_manual.*` |
| `ingest_wordpress.py` | `POST /run/oltp/ingest_wordpress` | `s_wordpress.*` |
| `ingest_yahoo_finance.py` | `POST /run/oltp/ingest_yahoo_finance` | `s_yahoo_finance.*` |
| `ingest_eurostat_fx.py` | `POST /run/oltp/ingest_eurostat_fx` | `s_euro_stat.fx_rates` |

MotherDuck sync for these schemas (where applicable) lives under [`../olap/`](../olap/) (`ingest_notion_md`, `ingest_eurostat`, `ingest_wordpress_md`, …).

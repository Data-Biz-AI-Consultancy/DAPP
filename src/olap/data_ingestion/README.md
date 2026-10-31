# OLAP data ingestion (dlt → MotherDuck)

All MotherDuck **ingest** scripts live here. n8n / callers trigger them via authenticated DAPP HTTP (`POST /run/ingest_*`), not by importing this package directly.

| Script | MotherDuck dataset / role |
|--------|---------------------------|
| `ingest_buffer.py` | `s_buffer` |
| `ingest_linkedin.py` | LinkedIn `s_*` |
| `ingest_substack.py` | `s_substack` |
| `ingest_zernio.py` | `s_zernio` |
| `ingest_nager.py` | Nager holidays |
| `ingest_cdb.py` | CDB REST → `s_cdb` / `s_cdp` |
| `ingest_reddit.py` | `s_reddit` |
| `ingest_meetup.py` | Meetup.com find pages → `s_meetup` (direct; `MEETUP_SEARCHES_JSON`, `MEETUP_LOOKBACK_DAYS`) |
| `ingest_eurostat.py` | `s_euro_stat` |
| `ingest_wordpress_md.py` | `s_wordpress` |
| `ingest_yahoo_finance_md.py` | `s_yahoo_finance` |
| `ingest_notion_md.py` | `s_notion` |
| `ingest_manual.py` | `s_manual` |
| `schema_sync.py` | Shared Postgres→MotherDuck table sync helper |

Transforms after ingest: [`../dbt/`](../dbt/) (dbt is OLAP-only). Reverse ETL: [`../reverse_etl.py`](../reverse_etl.py).

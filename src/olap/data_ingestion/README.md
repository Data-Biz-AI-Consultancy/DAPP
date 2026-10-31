# OLAP data ingestion (dlt → MotherDuck)

All MotherDuck **ingest** scripts live here. n8n / callers trigger them via authenticated DAPP HTTP (`POST /run/ingest_*`), not by importing this package directly.

| Script | MotherDuck dataset / role |
|--------|---------------------------|
| `ingest_buffer.py` | Buffer GraphQL API → `s_buffer` (direct; `BUFFER_API_KEY`, optional `BUFFER_POSTS_PAGE_SIZE`) |
| `ingest_linkedin.py` | LinkedIn `s_*` |
| `ingest_zernio.py` | Zernio REST API → `s_zernio` (direct; `ZERNIO_API_KEY`, optional `ZERNIO_API_BASE_URL`, `ZERNIO_REQUEST_DELAY_SEC`) |
| `ingest_nager.py` | Nager holidays |
| `ingest_cdb.py` | CDB REST → `s_cdb` / `s_cdp` |
| `ingest_reddit.py` | Reddit `/r/{name}/new.rss` → `s_reddit` (direct; `REDDIT_SUBREDDITS_JSON`, `REDDIT_LOOKBACK_DAYS`) |
| `ingest_meetup.py` | Meetup.com find pages → `s_meetup` (direct; `MEETUP_SEARCHES_JSON`, `MEETUP_LOOKBACK_DAYS`) |
| `ingest_eurostat.py` | `s_euro_stat` |
| `ingest_yahoo_finance_md.py` | Yahoo chart API → `s_yahoo_finance` (direct; `YAHOO_SYMBOLS` / `YAHOO_SYMBOLS_JSON`, `YAHOO_CHART_INTERVAL`, `YAHOO_CHART_RANGE` or `YAHOO_LOOKBACK_DAYS`) |
| `ingest_manual.py` | `s_manual` |

Notion / Substack for AI/RAG staging live under [`../../ai/connectors/`](../../ai/connectors/) (`POST /run/connectors/notion?mode=vectordb`, `/run/connectors/substack`) — **not** MotherDuck.
| `schema_sync.py` | Shared Postgres→MotherDuck table sync helper |

Transforms after ingest: [`../dbt/`](../dbt/) (dbt is OLAP-only). Reverse ETL: [`../reverse_etl.py`](../reverse_etl.py).

# OLAP data ingestion (dlt → MotherDuck)

DAPP is the private brain for any AI. Open source. Runs on your machine. MotherDuck is an optional DWH attach; the private default is lake + DuckDB. Offload (`POST /run/offload`) brings warehouse results home to the lake.

All MotherDuck **ingest** scripts live here. n8n / callers trigger them via authenticated DAPP HTTP (`POST /run/ingest` with a `source` id), not by importing this package directly.

**Shipped:** optional MotherDuck ingest through `/run/ingest`. **Planned:** deeper warehouse control plane work stays TBD and is not added here until it ships.

| Script | MotherDuck dataset / role |
|--------|---------------------------|
| `ingest_buffer.py` | Buffer GraphQL API → `s_buffer` (direct; `BUFFER_API_KEY`, optional `BUFFER_POSTS_PAGE_SIZE`) |
| `ingest_linkedin.py` | LinkedIn Member Data Portability REST → `s_linkedin` (direct; `LINKEDIN_ACCESS_TOKEN` or `LINKEDIN_MEMBER_DATA_PORTABILITY_API_TOKEN`, optional `LINKEDIN_API_VERSION`, `LINKEDIN_SNAPSHOT_PAGE_SIZE`, `LINKEDIN_REQUEST_DELAY_SEC`; parsers in `linkedin_portability.py`) |
| `ingest_zernio.py` | Zernio REST API → `s_zernio` (direct; `ZERNIO_API_KEY`, optional `ZERNIO_API_BASE_URL`, `ZERNIO_REQUEST_DELAY_SEC`) |
| `ingest_nager.py` | Nager holidays |
| `ingest_cdb.py` | CDB REST → `s_cdb` / `s_cdp` |
| `ingest_reddit.py` | Reddit `/r/{name}/new.rss` → `s_reddit` (direct; `REDDIT_SUBREDDITS_JSON`, `REDDIT_LOOKBACK_DAYS`) |
| `ingest_meetup.py` | Meetup.com find pages → `s_meetup` (direct; `MEETUP_SEARCHES_JSON`, `MEETUP_LOOKBACK_DAYS`) |
| `ingest_eurostat.py` | Eurostat JSON-stat API → `s_euro_stat` (direct; optional `EUROSTAT_GEO_CODES`, incl. FX via `ert_bil_eur_d`) |
| `ingest_yahoo_finance_md.py` | Yahoo chart API → `s_yahoo_finance` (direct; `YAHOO_SYMBOLS` / `YAHOO_SYMBOLS_JSON`, `YAHOO_CHART_INTERVAL`, `YAHOO_CHART_RANGE` or `YAHOO_LOOKBACK_DAYS`) |
| `ingest_manual.py` | `s_manual` |
| `schema_sync.py` | Shared Postgres→MotherDuck table sync helper |

Notion / Substack for AI/RAG staging live under [`../../ai/connectors/`](../../ai/connectors/) as **CLI only** — **not** MotherDuck and not HTTP. Live agent memories use `POST /memory/ingest` on pgvector.

Transforms after ingest: [`../dbt/`](../dbt/) (dbt is OLAP-only). Lake offload: [`../offload.py`](../offload.py) (`POST /run/offload`). Legacy Postgres reverse ETL CLI: [`../reverse_etl.py`](../reverse_etl.py).

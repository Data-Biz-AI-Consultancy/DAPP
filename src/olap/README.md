# OLAP Ingestion & Transformations (MotherDuck)

Pipelines that load into MotherDuck for analytics, modeling, and reporting.
Copied from Jager `src/dapp/olap` as the first DAPP extract batch (Jager repo untouched).

## Env

- `MOTHERDUCK_TOKEN` / `MOTHERDUCK_DATABASE` — MotherDuck destination
- `SOURCE_DATABASE_URL` — Postgres source for buffer/linkedin/substack/zernio sync and reverse ETL (Jager ops DB during transition)
- `CDB_SERVICE_URL` / `CDB_API_KEY` — for `ingest_cdb.py`

## Core pipelines

- `ingest_buffer.py` — `s_buffer` → MotherDuck
- `ingest_cdb.py` — CDB REST → MotherDuck `s_cdb` / `s_cdp`
- `ingest_linkedin.py` / `ingest_substack.py` / `ingest_zernio.py` / `ingest_nager.py`
- `ingest_reddit.py` / `ingest_meetup.py` / `ingest_eurostat.py`
- `ingest_wordpress_md.py` / `ingest_yahoo_finance_md.py` / `ingest_notion_md.py` / `ingest_manual.py`
- `reverse_etl.py` — analytics back to source Postgres
- `schema_sync.py` — shared Postgres→MotherDuck table sync helper

## Trigger via API

```bash
curl -X POST http://localhost:8002/run/ingest_cdb \
  -H "X-API-Key: $DAPP_API_KEY"
curl -X POST http://localhost:8002/run/dbt_build \
  -H "X-API-Key: $DAPP_API_KEY"
```

Or: `POST /run/ingest/{pipeline}` where `{pipeline}` is one of the names listed by `GET /run/pipelines`.

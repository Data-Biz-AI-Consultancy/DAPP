---
name: dapp-motherduck-olap
description: >-
  Use this skill when adding or operating DAPP MotherDuck work: dlt under
  src/olap/data_ingestion, dbt under src/olap/dbt (OLAP-only), SOURCE_DATABASE_URL
  vs DATABASE_URL, reverse ETL, CDB ingest, and authenticated /run FastAPI triggers.
---

# DAPP MotherDuck OLAP

DAPP owns the MotherDuck control plane: **data ingestion** (dlt), **transforms** (dbt), and reverse ETL. Triggered only via authenticated `/run/*` HTTP (or local scripts with the same env).

Layout:

```
src/olap/
├── data_ingestion/   # ingest_*.py + schema_sync.py
├── dbt/              # MotherDuck transforms (not used by AI connectors)
└── reverse_etl.py
```

## Env: `SOURCE_DATABASE_URL` vs `DATABASE_URL`

| Variable | Use |
|----------|-----|
| `SOURCE_DATABASE_URL` | Ops Postgres source for PG→MD sync and reverse-ETL destination preference |
| `DATABASE_URL` | DAPP VectorDB (memories). Fallback for OLAP helpers if `SOURCE_DATABASE_URL` is unset |
| `MOTHERDUCK_TOKEN` / `MOTHERDUCK_DATABASE` | MotherDuck destination (`staging` default) |
| `CDB_SERVICE_URL` / `CDB_API_KEY` | REST source for [`ingest_cdb.py`](../../../src/olap/data_ingestion/ingest_cdb.py) |

Helpers: [`src/utils/db_clients.py`](../../../src/utils/db_clients.py) (`get_source_db_engine`, MotherDuck pipelines). Always set `SCHEMA__MAX_TABLE_NESTING=0` before dlt (helpers do this).

## Data ingestion (`src/olap/data_ingestion/`)

| Script | Role |
|--------|------|
| `ingest_buffer.py` | `s_buffer` → MotherDuck |
| `ingest_linkedin.py` | LinkedIn Member Data Portability REST → `s_linkedin` (`LINKEDIN_ACCESS_TOKEN`; parsers in `linkedin_portability.py`) |
| `ingest_zernio.py` / `ingest_nager.py` | API / source schemas → MotherDuck (Substack → [`src/ai/connectors/`](../../../src/ai/connectors/)) |
| `ingest_cdb.py` | CDB REST → MotherDuck `s_cdb` / `s_cdp` |
| `ingest_meetup.py` | **Meetup.com → MotherDuck** `s_meetup` (scrape find pages; no Postgres) |
| `ingest_reddit.py` | **Reddit RSS → MotherDuck** `s_reddit` (`/r/{name}/new.rss`; no Postgres) |
| `ingest_eurostat.py` | Eurostat JSON-stat API → `s_euro_stat` (incl. FX; optional `EUROSTAT_GEO_CODES`) |
| `ingest_yahoo_finance_md.py` | **Yahoo chart API → MotherDuck** `s_yahoo_finance` (`query1.finance.yahoo.com/v8/finance/chart`; no Postgres) |
| `ingest_manual.py` | Manual ops landing → MotherDuck (Notion AI → [`src/ai/connectors/`](../../../src/ai/connectors/), not here) |
| `schema_sync.py` | Shared table sync helper |
| [`../reverse_etl.py`](../../../src/olap/reverse_etl.py) | Analytics back to ops Postgres |

Source connectors (API → ops Postgres): **Notion** under [`src/ai/connectors/notion/`](../../../src/ai/connectors/notion/) (`POST /run/connectors/notion?mode=ops|manual`). Eurostat / Yahoo use OLAP `data_ingestion/`, not connectors.

## dbt (`src/olap/dbt/`) — OLAP only

- Project: [`src/olap/dbt/dbt_project.yml`](../../../src/olap/dbt/dbt_project.yml), profiles: [`src/olap/dbt/profiles.yml`](../../../src/olap/dbt/profiles.yml)
- Layers: `staging`, `intermediate`, `marts`, `t_jager`, `t_reporting`
- API: `dbt build --project-dir olap/dbt --profiles-dir olap/dbt` with cwd `src/`
- Do **not** use this dbt project for VectorDB / AI connector feature stores outside MotherDuck OLAP

## API triggers (`/run`)

Router: [`src/api/routes/olap.py`](../../../src/api/routes/olap.py). Runner: [`src/api/pipeline_runner.py`](../../../src/api/pipeline_runner.py).

| Method | Path | Notes |
|--------|------|--------|
| `GET` | `/run/pipelines` | Lists known OLAP ingest jobs + transform aliases |
| `POST` | `/run/ingest/{pipeline}` | Generic trigger |
| `POST` | `/run/ingest_buffer`, `/run/ingest_cdb`, … | Jager-compatible aliases |
| `POST` | `/run/reverse_etl` | Reverse ETL |
| `POST` | `/run/dbt_build` | Also `/run/dbt_transform` |

## Adding an ingest pipeline

1. Add `src/olap/data_ingestion/ingest_<name>.py`.
2. Register in `OLAP_PIPELINES` in [`pipeline_runner.py`](../../../src/api/pipeline_runner.py).
3. Optionally add a Jager-compatible alias in [`olap.py`](../../../src/api/routes/olap.py).
4. Update this skill + [`src/olap/data_ingestion/README.md`](../../../src/olap/data_ingestion/README.md).

Auth: [dapp-api-auth](../dapp-api-auth/SKILL.md). Overview: [dapp-data-plane](../dapp-data-plane/SKILL.md).

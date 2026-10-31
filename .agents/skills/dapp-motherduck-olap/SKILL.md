---
name: dapp-motherduck-olap
description: >-
  Use this skill when adding or operating DAPP MotherDuck work: dlt OLAP pipelines
  under src/olap, dbt under src/dbt, SOURCE_DATABASE_URL vs DATABASE_URL, reverse ETL,
  CDB ingest, and authenticated /run FastAPI triggers.
---

# DAPP MotherDuck OLAP

DAPP owns the MotherDuck control plane: ingest (dlt), transforms (dbt), and reverse ETL. Triggered only via authenticated `/run/*` HTTP (or local scripts with the same env).

## Env: `SOURCE_DATABASE_URL` vs `DATABASE_URL`

| Variable | Use |
|----------|-----|
| `SOURCE_DATABASE_URL` | Ops Postgres source for buffer/linkedin/substack/zernio sync and reverse-ETL destination preference (Jager ops DB during extract) |
| `DATABASE_URL` | DAPP VectorDB (memories). Fallback for OLAP helpers if `SOURCE_DATABASE_URL` is unset — avoid pointing VectorDB at OLAP sync in production dual-run |
| `MOTHERDUCK_TOKEN` / `MOTHERDUCK_DATABASE` | MotherDuck destination (`staging` default) |
| `CDB_SERVICE_URL` / `CDB_API_KEY` | REST source for [`ingest_cdb.py`](../../../src/olap/ingest_cdb.py) |

Helpers: [`src/utils/db.py`](../../../src/utils/db.py) (`get_db_engine`, `create_motherduck_pipeline`, `create_postgres_pipeline`). Always set `SCHEMA__MAX_TABLE_NESTING=0` before dlt (helpers do this).

Colocated notes: [`src/olap/README.md`](../../../src/olap/README.md).

## Pipelines (`src/olap/`)

| Script | Role |
|--------|------|
| `ingest_buffer.py` | `s_buffer` → MotherDuck |
| `ingest_linkedin.py` | LinkedIn schemas → MotherDuck |
| `ingest_substack.py` | Substack → MotherDuck |
| `ingest_zernio.py` | Zernio → MotherDuck |
| `ingest_nager.py` | Nager holidays → MotherDuck |
| `ingest_cdb.py` | CDB REST → MotherDuck `s_cdb` / `s_cdp` |
| `ingest_reddit.py` / `ingest_meetup.py` / `ingest_eurostat.py` | Remaining `s_*` → MotherDuck |
| `ingest_wordpress_md.py` / `ingest_yahoo_finance_md.py` / `ingest_notion_md.py` / `ingest_manual.py` | OLTP landing zones → MotherDuck |
| `reverse_etl.py` | Analytics back to source Postgres |

OLTP writers (API → ops Postgres): [`src/oltp/`](../../../src/oltp/) via `POST /run/oltp/*`.

## dbt (`src/dbt/`)

- Project: [`src/dbt/dbt_project.yml`](../../../src/dbt/dbt_project.yml), profiles: [`src/dbt/profiles.yml`](../../../src/dbt/profiles.yml)
- Layers include `staging`, `intermediate`, `marts`, `t_jager`, `t_reporting` (copied extract; evolve in DAPP going forward)
- API trigger runs: `dbt build --project-dir dbt --profiles-dir dbt` with cwd `src/`

## API triggers (`/run`)

Router: [`src/api/routes/olap.py`](../../../src/api/routes/olap.py). Runner map: [`src/api/pipeline_runner.py`](../../../src/api/pipeline_runner.py). All require `X-API-Key`.

| Method | Path | Notes |
|--------|------|--------|
| `GET` | `/run/pipelines` | Lists known OLAP jobs + transform aliases |
| `POST` | `/run/ingest/{pipeline}` | Generic trigger (`ingest_buffer`, `ingest_cdb`, …) |
| `POST` | `/run/ingest_buffer`, `/run/ingest_cdb`, … | Jager-compatible aliases (incl. `/run/ingest_cdp` → `ingest_cdb`) |
| `POST` | `/run/reverse_etl` | Reverse ETL |
| `POST` | `/run/dbt_build` | Also aliased as `/run/dbt_transform` |

```bash
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8002/run/pipelines
curl -X POST -H "X-API-Key: $DAPP_API_KEY" http://localhost:8002/run/ingest_cdb
curl -X POST -H "X-API-Key: $DAPP_API_KEY" http://localhost:8002/run/dbt_build
```

## Adding a pipeline

1. Add `src/olap/ingest_<name>.py` using `create_motherduck_pipeline` / `get_db_engine`.
2. Register the command in `OLAP_PIPELINES` in [`pipeline_runner.py`](../../../src/api/pipeline_runner.py).
3. Optionally add a Jager-compatible alias route in [`olap.py`](../../../src/api/routes/olap.py).
4. Update this skill, [`src/olap/README.md`](../../../src/olap/README.md), and root [`AGENTS.md`](../../../AGENTS.md).

Auth / caller contract: [dapp-api-auth](../dapp-api-auth/SKILL.md). Overview: [dapp-data-plane](../dapp-data-plane/SKILL.md).

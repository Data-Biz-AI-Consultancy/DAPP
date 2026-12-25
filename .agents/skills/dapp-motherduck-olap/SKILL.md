---
name: dapp-motherduck-olap
description: >-
  Use this skill when adding or operating DAPP MotherDuck work: dlt under
  src/olap/data_ingestion, transforms under src/olap/dbt (OLAP-only), SOURCE_DATABASE_URL,
  lake offload (MD → private lake), CDB ingest, and authenticated /run FastAPI triggers
  (optional DWH attach; analytics via /run/*).
---

# DAPP MotherDuck OLAP

DAPP is the private brain for any AI. MotherDuck is an optional DWH attach. The private default is lake + DuckDB. When operators attach MotherDuck, DAPP owns **data ingestion** (dlt), **transforms** (internal engine under `src/olap/dbt/`), and **offload** (MotherDuck → private lake). Offload brings warehouse results home to the lake. Triggered only via authenticated `/run/*` HTTP (or local scripts with the same env).

**Shipped:** optional MotherDuck DWH attach via `/run/*`. **Planned:** deeper data warehouse control plane (TBD). Keep using the current `/run/ingest`, `/run/transform`, and `/run/offload` routes. Public docs: [website/docs/managed-analytics.md](../../../website/docs/managed-analytics.md) and [website/docs/motherduck.md](../../../website/docs/motherduck.md) under Integrations. The parent page is Managed analytics. Old `/docs/features/managed-analytics` and `/docs/dwh` redirect to `/docs/managed-analytics`.

Layout:

```
src/olap/
├── data_ingestion/   # ingest_*.py + schema_sync.py
├── dbt/              # MotherDuck transforms (not used by AI staging scripts)
├── offload.py        # MotherDuck → lake (POST /run/offload)
└── reverse_etl.py    # Legacy MD → ops Postgres (CLI only; not /run)
```

## Env: `SOURCE_DATABASE_URL`

| Variable | Use |
|----------|-----|
| `SOURCE_DATABASE_URL` | **Required** ops Postgres for PG→MD sync (and legacy reverse ETL CLI). No memories-Postgres fallback. |
| `MOTHERDUCK_TOKEN` / `MOTHERDUCK_DATABASE` | MotherDuck destination (`staging` default) |
| `LAKE_S3_*` | **Required** for `POST /run/offload` (503 when missing) |
| `CDB_SERVICE_URL` / `CDB_API_KEY` | REST source for [`ingest_cdb.py`](../../../src/olap/data_ingestion/ingest_cdb.py) |

Routing: default analytics → `/run/*`; PII/sensitive → `/lake`; Hermes memories → pgvector; skills / state / soul / backups → lake `hermes/{instance}/` (not MotherDuck).

Helpers: [`src/utils/db_clients.py`](../../../src/utils/db_clients.py) (`get_source_db_engine` / `require_source_database_url`, MotherDuck pipelines). Always set `SCHEMA__MAX_TABLE_NESTING=0` before dlt (helpers do this).

## Data ingestion (`src/olap/data_ingestion/`)

| Script | API `source` | Role |
|--------|--------------|------|
| `ingest_buffer.py` | `buffer` | → MotherDuck `s_buffer` |
| `ingest_linkedin.py` | `linkedin` | LinkedIn Member Data Portability → `s_linkedin` |
| `ingest_zernio.py` | `zernio` | → MotherDuck |
| `ingest_nager.py` | `nager` | → MotherDuck |
| `ingest_cdb.py` | `cdb` | CDB/CDP REST → `s_cdb` / `s_cdp` (no separate `cdp` API source) |
| `ingest_meetup.py` | `meetup` | Meetup.com → `s_meetup` |
| `ingest_reddit.py` | `reddit` | Reddit RSS → `s_reddit` |
| `ingest_eurostat.py` | `eurostat` | Eurostat → `s_euro_stat` |
| `ingest_yahoo_finance_md.py` | `yahoo_finance` | Yahoo chart API → `s_yahoo_finance` |
| `ingest_manual.py` | `manual` | Manual ops landing → MotherDuck |
| `schema_sync.py` | — | Shared table sync helper |
| [`../offload.py`](../../../src/olap/offload.py) | — | MotherDuck → lake via `POST /run/offload` |
| [`../reverse_etl.py`](../../../src/olap/reverse_etl.py) | — | Legacy MD → ops Postgres (manual/CLI only; **not** a `/run` route) |

Legacy Notion/Substack → memory-staging CLIs under [`src/ai/connectors/`](../../../src/ai/connectors/) are **retired** (raise at runtime). Re-ingest via `POST /memory/ingest`.

## Data transformation (`src/olap/dbt/`) — OLAP only

- Project: [`src/olap/dbt/dbt_project.yml`](../../../src/olap/dbt/dbt_project.yml), profiles: [`src/olap/dbt/profiles.yml`](../../../src/olap/dbt/profiles.yml)
- Layers: `staging`, `intermediate`, `marts`, `t_jager`, `t_reporting`
- Public API: `POST /run/transform` (OpenAPI tag **OLAP**; response `pipeline=transform`); same tag for `/run/ingest*` and `/run/offload`
- Engine detail (skills/code only): runner invokes `dbt build --project-dir olap/dbt --profiles-dir olap/dbt` with cwd `src/`
- Do **not** dual-write Hermes memories into MotherDuck; memories stay on pgvector. Skills / state / soul stay on the lake.

## Offload (`POST /run/offload`)

MotherDuck → private lake landing (warehouse compute → object lake):

- Body: `{ "tables": ["t_jager.public_holidays", …], "format": "parquet"|"jsonl" }` (empty `tables` → default `t_jager` mart set; default format `parquet`)
- Lands at **`raw/olap-offload/{ts}/`** as Parquet or JSONL plus `manifest.json`
- **Not** Hermes park-upload (`POST /backup`)
- **Not** ops-Postgres reverse ETL (legacy [`reverse_etl.py`](../../../src/olap/reverse_etl.py) remains CLI-only)
- Auth: same as other `/run` routes; **503** if `LAKE_S3_*` not configured

## API triggers (`/run`)

Router: [`src/api/routes/olap.py`](../../../src/api/routes/olap.py). Runner: [`src/api/pipeline_runner.py`](../../../src/api/pipeline_runner.py).

| Method | Path | Notes |
|--------|------|--------|
| `GET` | `/run/ingest/sources` | Catalog of allowed `source` ids + descriptions |
| `POST` | `/run/ingest` | Body `{ "source", "table?", "options?" }` |
| `POST` | `/run/transform` | OLAP data transformation |
| `POST` | `/run/offload` | MotherDuck → private lake (`raw/olap-offload/{ts}/`) |

`POST /run/export` is **removed** (was MD → ops Postgres). Use `/run/offload` for MD → lake.

Optional `table` / `options` are passed to the subprocess as `DAPP_INGEST_TABLE` and `DAPP_INGEST_OPTIONS` (JSON); unused sources ignore them.

## Adding an ingest pipeline

1. Add `src/olap/data_ingestion/ingest_<name>.py`.
2. Register the public `source` id in `INGEST_SOURCES` in [`pipeline_runner.py`](../../../src/api/pipeline_runner.py).
3. Update this skill + [`src/olap/data_ingestion/README.md`](../../../src/olap/data_ingestion/README.md).

## Private lake Iceberg extension (not `/run` offload destination for Phase 1)

When MotherDuck is attached, it remains the optional warehouse for ingest/transform/offload. Offload Phase 1 writes landing files under `raw/olap-offload/`, bringing warehouse results home to the lake; the private lake `warehouse/` prefix is an **owned Iceberg extension** on SeaweedFS/R2/S3 (see [dapp-private-lake](../dapp-private-lake/SKILL.md)):

- Query path today: authenticated **`POST /lake/query`** (DuckDB against `LAKE_S3_*`; optional `LAKEKEEPER_URL`).
- Do **not** route lake queries through `/run/*`; do not give callers raw lake credentials.
- Native MotherDuck Iceberg attach may come later; Phase 1 is DAPP-mediated only.

Auth: [dapp-api-auth](../dapp-api-auth/SKILL.md). Overview: [dapp-data-plane](../dapp-data-plane/SKILL.md).

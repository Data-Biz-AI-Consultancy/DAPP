---
name: dapp-data-plane
description: >-
  Use this skill when developing or operating the DAPP headless data control plane:
  dedicated pgvector VectorDB (memories), MotherDuck OLAP/ML jobs, and authenticated
  HTTP APIs consumed by Jager n8n and other apps.
---

# DAPP Data Plane

## Responsibilities

1. **PG Vector** — `dapp-db` (pgvector). Schemas: `m_staging`, `m_embeddings`, `m_fact`, `m_episodic`.
2. **MotherDuck control plane** — dlt / dbt under `src/olap` and `src/dbt`; ML under `src/ml`.
3. **API** — FastAPI in `src/api`. Callers authenticate with `X-API-Key: $DAPP_API_KEY`.

Jager owns n8n orchestration only. CDB stays a separate CRM stack. MCP is deferred.
Do **not** modify the Jager repo until an explicit cutover; DAPP holds a copy of the MotherDuck + ML batch.

## Ports (local)

| Service | Host | Internal |
|---------|------|----------|
| `dapp-api` | `8002` | `8000` |
| `dapp-db` | `5434` | `5432` |

Production later joins `jager_network` via Jager-Deployment (same pattern as CDB).

## Env contract

- `DATABASE_URL` — DAPP pgvector Postgres (memories)
- `SOURCE_DATABASE_URL` — Jager ops Postgres for OLAP sync / reverse ETL / stock ML (transition)
- `MOTHERDUCK_TOKEN` / `MOTHERDUCK_DATABASE` — only on DAPP (OLAP + LinkedIn timeslot ML)
- `CDB_SERVICE_URL` / `CDB_API_KEY` — for `ingest_cdb`
- `DAPP_API_KEY` — shared with callers (Jager n8n); never commit real values

## Fresh VectorDB policy

Do **not** migrate Jager `m_*` data. Re-ingest from Notion and other sources into the empty store created by `sql/init/`.

## API surface

- `GET /healthz` — no auth
- Memory stubs: `POST /memory/ingest/{source}`, `/memory/embed`, `/memory/distill`, `/memory/episodic`, `/memory/search`
- OLAP (live subprocess runners):
  - `GET /run/pipelines`
  - `POST /run/ingest/{pipeline}` and Jager aliases (`/run/ingest_cdb`, `/run/ingest_buffer`, …)
  - `POST /run/dbt_build` / `/run/dbt_transform`
  - `POST /run/reverse_etl`
- ML (mounted from `src/ml/main.py`, all require `X-API-Key`):
  - `POST /predict`, `/evaluate`, `/backtest` — stock (ops Postgres)
  - `POST /linkedin-timeslot/train-validate`, `/linkedin-timeslot/predict` — MotherDuck

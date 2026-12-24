# OLAP (MotherDuck)

DAPP is the private brain for any AI. Open source. Runs on your machine. The private default is lake + DuckDB. MotherDuck is an optional DWH attach; this package is the `/run/*` ingest, transform, and offload surface. Offload brings warehouse results home to the lake.

Owns analytical **ingest**, **data transformation**, and **offload** (MotherDuck → private lake).

**Shipped:** optional MotherDuck DWH attach via `/run/*`. **Planned:** deeper data warehouse control plane (TBD). This package is the current `/run` surface.

```
src/olap/
├── data_ingestion/   # dlt loaders → MotherDuck (POST /run/ingest)
├── dbt/              # MotherDuck transforms (POST /run/transform)
├── offload.py        # MotherDuck → lake (POST /run/offload)
└── reverse_etl.py    # Legacy MD → ops Postgres (CLI only; not /run)
```

## Env

| Variable | Use |
|----------|-----|
| `MOTHERDUCK_TOKEN` / `MOTHERDUCK_DATABASE` | Destination |
| `SOURCE_DATABASE_URL` | Ops Postgres for PG→MD sync (and legacy reverse ETL CLI) |
| `LAKE_S3_*` | Required for `POST /run/offload` |
| `CDB_SERVICE_URL` / `CDB_API_KEY` | `data_ingestion/ingest_cdb.py` |

## Trigger via API

```bash
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8000/run/ingest/sources
curl -X POST http://localhost:8000/run/ingest \
  -H "X-API-Key: $DAPP_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"source":"cdb"}'
curl -X POST http://localhost:8000/run/transform -H "X-API-Key: $DAPP_API_KEY"
curl -X POST http://localhost:8000/run/offload \
  -H "X-API-Key: $DAPP_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"tables":["public_holidays"],"format":"parquet"}'
```

Offload lands under `raw/olap-offload/{ts}/` (Parquet/JSONL + `manifest.json`). It is **not** Hermes park-upload and **not** ops-Postgres reverse ETL. `POST /run/export` is removed.

`GET /run/ingest/sources` lists registered ingest sources. Details: [`data_ingestion/README.md`](data_ingestion/README.md).

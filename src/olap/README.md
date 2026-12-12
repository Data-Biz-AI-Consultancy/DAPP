# OLAP (MotherDuck)

Owns analytical **ingest**, **data transformation**, and **export** (reverse ETL).

```
src/olap/
├── data_ingestion/   # dlt loaders → MotherDuck (POST /run/ingest)
├── dbt/              # MotherDuck transforms (POST /run/transform)
└── reverse_etl.py    # MotherDuck → ops Postgres (POST /run/export)
```

## Env

| Variable | Use |
|----------|-----|
| `MOTHERDUCK_TOKEN` / `MOTHERDUCK_DATABASE` | Destination |
| `SOURCE_DATABASE_URL` | Ops Postgres for PG→MD sync and export |
| `CDB_SERVICE_URL` / `CDB_API_KEY` | `data_ingestion/ingest_cdb.py` |

## Trigger via API

```bash
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8002/run/ingest/sources
curl -X POST http://localhost:8002/run/ingest \
  -H "X-API-Key: $DAPP_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"source":"cdb"}'
curl -X POST http://localhost:8002/run/transform -H "X-API-Key: $DAPP_API_KEY"
curl -X POST http://localhost:8002/run/export -H "X-API-Key: $DAPP_API_KEY"
```

`GET /run/ingest/sources` lists registered ingest sources. Details: [`data_ingestion/README.md`](data_ingestion/README.md).

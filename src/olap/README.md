# OLAP (MotherDuck)

Owns analytical **ingest**, **dbt transforms**, and **reverse ETL**.

```
src/olap/
├── data_ingestion/   # dlt loaders → MotherDuck (POST /run/ingest_*)
├── dbt/              # MotherDuck transforms only (POST /run/dbt_build)
└── reverse_etl.py    # MotherDuck → ops Postgres
```

## Env

| Variable | Use |
|----------|-----|
| `MOTHERDUCK_TOKEN` / `MOTHERDUCK_DATABASE` | Destination |
| `SOURCE_DATABASE_URL` | Ops Postgres for PG→MD sync and reverse ETL |
| `CDB_SERVICE_URL` / `CDB_API_KEY` | `data_ingestion/ingest_cdb.py` |

## Trigger via API

```bash
curl -X POST http://localhost:8002/run/ingest_cdb -H "X-API-Key: $DAPP_API_KEY"
curl -X POST http://localhost:8002/run/dbt_build -H "X-API-Key: $DAPP_API_KEY"
curl -X POST http://localhost:8002/run/reverse_etl -H "X-API-Key: $DAPP_API_KEY"
```

`GET /run/pipelines` lists registered ingest jobs. Details: [`data_ingestion/README.md`](data_ingestion/README.md).

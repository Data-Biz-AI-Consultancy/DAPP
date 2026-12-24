---
title: MotherDuck
---

# MotherDuck

When a job needs managed warehouse scale, attach MotherDuck. Results come home to the lake so the brain can see them.

Day-to-day private work stays on the lake plus DuckDB. MotherDuck is optional. The AI never receives `MOTHERDUCK_TOKEN`.

Use MotherDuck for CRM sync or warehouse jobs. Keep PII and sensitive tabular data on the lake.

## What you can do today

Trigger ingest, transform, and offload through authenticated `/run/*`. Offload writes warehouse results under `raw/olap-offload/{ts}/`. Lake SQL stays on `POST /lake/query`.

| Method | Path | Role |
|--------|------|------|
| `GET` | `/run/ingest/sources` | Catalog of ingest `source` ids |
| `POST` | `/run/ingest` | Body `{ "source", "table?", "options?" }` |
| `POST` | `/run/transform` | OLAP data transformation |
| `POST` | `/run/offload` | MotherDuck → private lake (`raw/olap-offload/{ts}/`) |

Ingest sources: `buffer`, `zernio`, `linkedin`, `nager`, `cdb`, `reddit`, `meetup`, `eurostat`, `yahoo_finance`, `manual`.

`MOTHERDUCK_TOKEN` is optional for the private-machine core. It is required to run ingest, transform, and offload. `GET /run/ingest/sources` is a catalog and does not call MotherDuck. Ops Postgres sync needs `SOURCE_DATABASE_URL`. Offload needs `LAKE_S3_*`.

Example:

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

## Planned

A deeper warehouse control plane is TBD. Ingest, transform, and offload are the shipped HTTP surface.

## Related

- [Architecture](../architecture.md)
- [Private lake](./private-lake.md)
- [API overview](../api.md)

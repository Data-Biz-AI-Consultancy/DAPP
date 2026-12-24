---
title: MotherDuck
---

# MotherDuck

MotherDuck is the optional proprietary DWH attach. Private default analytics is the lake plus DuckDB (`POST /lake/query`). Attach MotherDuck when you want managed warehouse scale or CRM sync. Trigger jobs only through authenticated `/run/*` HTTP (or local scripts with the same env). Offload brings warehouse results home to the lake so the brain can see them. The AI never receives `MOTHERDUCK_TOKEN`.

Locked routing still sends default analytics / CRM sync through MotherDuck via `/run/*` when that attach is in use. PII / sensitive tabular stays on the lake.

## Shipped: `/run`

| Method | Path | Role |
|--------|------|------|
| `GET` | `/run/ingest/sources` | Catalog of ingest `source` ids |
| `POST` | `/run/ingest` | Body `{ "source", "table?", "options?" }` |
| `POST` | `/run/transform` | OLAP data transformation |
| `POST` | `/run/offload` | MotherDuck → private lake (`raw/olap-offload/{ts}/`) |

Ingest sources: `buffer`, `zernio`, `linkedin`, `nager`, `cdb`, `reddit`, `meetup`, `eurostat`, `yahoo_finance`, `manual`. `cdb` covers CDB/CDP; there is no separate `cdp` source.

`POST /run/export` is removed. Offload is **not** Hermes park-upload (`POST /backup`) and **not** ops-Postgres reverse ETL. `LAKE_S3_*` is required for offload (`503` when missing).

`SOURCE_DATABASE_URL` is required for ops Postgres PG→MD sync.

`MOTHERDUCK_TOKEN` is optional for the private-machine core (memories, lake, skills, state, soul). It is required to run ingest, transform, and offload jobs. `GET /run/ingest/sources` is a catalog and does not call MotherDuck.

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

Lake SQL does **not** go through `/run/*`. Use `POST /lake/query`.

## Planned: deeper DWH control plane

**TBD.** Ingest, transform, and offload are the shipped HTTP control plane. A broader DWH surface is not specified yet.

## Related

- [Architecture](../architecture.md)
- [Private lake](./private-lake.md)
- [API overview](../api.md)

---
title: MotherDuck
sidebar_label: MotherDuck
---

# MotherDuck

MotherDuck is the shipped optional [managed analytics](./managed-analytics.md) attach. When a warehouse job needs managed scale, attach MotherDuck. Results come home to the lake so the brain can see them.

Day-to-day private work stays on the lake plus DuckDB. This attach is optional. Callers send `DAPP_API_KEY`. Warehouse credentials stay inside DAPP.

Use this attach for CRM sync or warehouse jobs. Keep PII and sensitive tabular data on the lake. Day-to-day queries stay on [private analytics](./features/private-analytics.md).

## Routing

Default analytics and CRM sync go through MotherDuck via `/run/*`. After offload, warehouse copies live on the lake for the brain. DAPP does not own n8n orchestration or the CDB CRM product surface. Those callers talk HTTP.

## What you can do today

Trigger ingest, transform, and offload through authenticated `/run/*`. Offload writes warehouse results under `raw/olap-offload/{ts}/`. Lake SQL stays on `POST /lake/query`.

| Method | Path | Role |
|--------|------|------|
| `GET` | `/run/ingest/sources` | Catalog of ingest `source` ids |
| `POST` | `/run/ingest` | Body `{ "source", "table?", "options?" }` |
| `POST` | `/run/transform` | OLAP data transformation |
| `POST` | `/run/offload` | Warehouse → private lake (`raw/olap-offload/{ts}/`) |

OpenAPI tag **OLAP** covers `/run/*`. `POST /run/export` is not mounted.

Ingest sources: `buffer`, `zernio`, `linkedin`, `nager`, `cdb`, `reddit`, `meetup`, `eurostat`, `yahoo_finance`, `manual`.

Warehouse credentials are required to run ingest, transform, and offload. `GET /run/ingest/sources` is a catalog. Ops Postgres sync needs `SOURCE_DATABASE_URL`. Offload needs `LAKE_S3_*`. The private-machine core can run without this attach.

## Operator / implementation

Set `MOTHERDUCK_TOKEN` to run ingest, transform, and offload. The private-machine core and `/readyz` can run without that token. The AI never receives `MOTHERDUCK_TOKEN`. `GET /run/ingest/sources` does not call MotherDuck.

Offload copies MotherDuck results home to the lake under `raw/olap-offload/{ts}/`.

`MOTHERDUCK_TOKEN` is optional for the private-machine core and for `/readyz`. It is required to run ingest, transform, or offload. Shipped `docker-compose.production.yml` still interpolates `MOTHERDUCK_TOKEN` as required at compose start (`:?MOTHERDUCK_TOKEN is required`). Local `docker-compose.yml` allows an empty token (`${MOTHERDUCK_TOKEN:-}`). The AI never receives `MOTHERDUCK_TOKEN`.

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

A deeper warehouse control plane is TBD and planned **LATER**. Ingest, transform, and offload are the shipped HTTP surface. See [Managed analytics](./managed-analytics.md) and the [roadmap](./roadmap.md).

## Related

- [Managed analytics](./managed-analytics.md)
- [Integrations](./integrations.md)
- [Private analytics](./features/private-analytics.md)
- [Private lake](./features/private-lake.md)
- [API](./api.md)
- [Getting started](./getting-started.md)

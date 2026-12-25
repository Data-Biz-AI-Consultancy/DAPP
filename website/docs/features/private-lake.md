---
title: Private lake
---

# Private lake

The lake is what the brain can see. Drop a file you own. Query it on your machine.

A brain that only stores sentences can recall. A brain that can open this lake can work on your actual stuff: files, tables, skills, soul, state, and ontology. [Artifacts](./artifacts.md) are the planned working-file store on this lake.

Day-to-day queries on this lake are [private analytics](./private-analytics.md): lake plus DuckDB on hardware you control.

## Routing

PII and sensitive tabular data land on the lake under `raw/` and promote to `warehouse/`. Hermes skills, state, soul, ontology, and backups stay on `hermes/{instance}/`. Files and tables land here so the brain can see them. There is no lake↔MotherDuck backup plane. After MotherDuck offload, warehouse copies live on the lake under `raw/olap-offload/{ts}/`.

## What you can do today

Put landing objects, list them, download them, and run read-only DuckDB SQL. [DAPP Face](./dapp-face.md) is the human window; the Face lake screen is NOW. Until that screen lands, local compose still offers operator lake views at `http://localhost:4213`, `http://localhost:8888`, and `http://localhost:9333`. Those operator views have no product auth by default.

Callers never receive raw S3 credentials. SeaweedFS runs in compose; R2 or S3 works when you point `LAKE_S3_*` at a store you control.

OpenAPI tag **Lake** covers `/lake/*`. Shipped lake routes:

| Method | Path | Role |
|--------|------|------|
| `GET` | `/lake/health` | S3 / Lakekeeper readiness |
| `PUT` | `/lake/objects` | Landing put under `raw/` |
| `POST` | `/lake/objects/json` | Small JSON put |
| `GET` | `/lake/objects` | List under `raw/` |
| `GET` | `/lake/objects/{key}` | Download landing object |
| `POST` | `/lake/query` | Read-only DuckDB SQL (`SELECT`/`WITH`) |

`POST /lake/query` body: `sql`, optional `max_rows` (default 500, max 5000).

Lake zones:

| Zone | Prefix | Role |
|------|--------|------|
| Iceberg warehouse | `warehouse/` | Open tabular warehouse |
| Hermes | `hermes/{instance_id}/…` | Skills, state, soul, ontology, park-only backups |
| Landing | `raw/` | Schema-free sensitive blobs, including MotherDuck offload |

Skills, state, soul, ontology, and backups are exposed as OpenAPI **AI**, not `/lake`. Live memories are pgvector. See [private brain](./private-brain.md) and [ontology](./ontology.md).

`/readyz` requires the lake. Lake routes return `503` when the store is missing or unreachable. `/readyz` needs `LAKE_S3_*` and pgvector. It does not prove MotherDuck connectivity.

Production lake secret names: `LAKE_S3_ACCESS_KEY`, `LAKE_S3_SECRET_KEY`. Inject at deploy time.

## Planned

[Artifacts](./artifacts.md) on this lake are planned NEXT. There is no artifacts API yet.

## Related

- [Artifacts](./artifacts.md)
- [Private brain](./private-brain.md)
- [Private analytics](./private-analytics.md)
- [Managed analytics](../managed-analytics.md)
- [MotherDuck](../motherduck.md)
- [Getting started](../getting-started.md)

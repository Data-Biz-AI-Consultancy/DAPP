---
title: Private lake
---

# Private lake

The lake is what the brain can see. Drop a file you own. Query it on your machine.

A brain that only stores sentences can recall. A brain that can open this lake can work on your actual stuff: files, tables, skills, soul, state, and ontology. Artifacts come later.

Day-to-day queries on this lake are [private analytics](./private-analytics.md): lake plus DuckDB on hardware you control.

## What you can do today

Put landing objects, list them, download them, and run read-only DuckDB SQL. Local compose also serves a DuckDB UI at `http://localhost:4213`.

Callers never receive raw S3 credentials. SeaweedFS runs in compose; R2 or S3 works when you point `LAKE_S3_*` at a store you control.

Shipped lake routes:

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
| Landing | `raw/` | Schema-free sensitive blobs, including managed analytics offload |

Skills, state, soul, ontology, and backups are exposed as OpenAPI **AI**, not `/lake`. Live memories are pgvector. See [private brain](./private-brain.md) and [ontology](./ontology.md).

`/readyz` requires the lake. Lake routes return `503` when the store is missing or unreachable.

## Planned

Artifacts on this lake are planned NEXT. There is no artifacts API yet.

## Related

- [Private brain](./private-brain.md)
- [Private analytics](./private-analytics.md)
- [Architecture](../architecture.md)
- [API overview](../api.md)
- [Managed analytics](./managed-analytics.md)

---
title: Private lake
---

# Private lake

The private lake is what the brain can see. Files, tables, skills, soul, state, and later artifacts live here. SeaweedFS in local/production compose, or Cloudflare R2 / AWS S3 via `LAKE_S3_*`. Callers never receive raw S3 credentials.

A brain that only stores sentences can recall. A brain that can open this lake can work on your actual stuff. Private default analytics is DuckDB over this lake. MotherDuck is optional; offload brings warehouse results home to `raw/`.

`/readyz` requires `LAKE_S3_*`. Lake routes return `503` when the store is missing or unreachable. The API process does not crash if the lake is down at boot.

## Zones

| Zone | Prefix | Role |
|------|--------|------|
| Iceberg warehouse | `warehouse/` | Open tabular warehouse. Query via DAPP-mediated DuckDB on `POST /lake/query`. |
| Hermes | `hermes/{instance_id}/…` | `config/`, `state/`, `skills/`, park-only `backups/{ts}/` (legacy park `memories/{ts}/`) |
| Landing | `raw/` | Schema-free sensitive blobs, including OLAP offload under `raw/olap-offload/{ts}/` |

Skills are a Hermes subset, not a top-level lake zone. Default instance id: `HERMES_INSTANCE_ID=default`.

## Shipped: HTTP `/lake`

| Method | Path | Role |
|--------|------|------|
| `GET` | `/lake/health` | S3 / Lakekeeper readiness |
| `PUT` | `/lake/objects` | Landing put under `raw/` |
| `POST` | `/lake/objects/json` | Small JSON put |
| `GET` | `/lake/objects` | List under `raw/` (+ optional `prefix`) |
| `GET` | `/lake/objects/{key}` | Download landing object |
| `POST` | `/lake/query` | Read-only DuckDB SQL (`SELECT`/`WITH`) |

`POST /lake/query` body: `sql`, optional `max_rows` (default 500, max 5000).

## Shipped: local DuckDB UI

Local compose only: open `http://localhost:4213` after `docker compose up`. Auth on that UI: **none** (local ops). Not included in production compose.

## Shipped: Hermes skills, state, soul, backups

These stay on the lake under `hermes/{instance}/`, exposed as OpenAPI **AI** (not `/lake`):

| Surface | Lake path |
|---------|-----------|
| `/skills/*` | `hermes/{id}/skills/{name}/` (embeddings in `skills/_embeddings/`) |
| `/state/*` | `hermes/{id}/state/{namespace}/{key}.json` |
| `/config/soul` | `hermes/{id}/config/soul.json` |
| `POST\|GET /backup` | Park-only under `hermes/{id}/backups/{ts}/` (legacy `vectordb` → `memories/{ts}/`) |

Live memories are **not** lake files. They are pgvector. See [memories](./memories.md).

MotherDuck → lake offload is `POST /run/offload` into `raw/olap-offload/{ts}/`. That is not Hermes park-upload. After offload, the brain queries those objects on the lake.

## Planned: artifacts on the lake

**Planned.** Store artifacts on this lake. No artifacts API is shipped yet.

## Related

- [Architecture](../architecture.md)
- [API overview](../api.md)
- [MotherDuck](./motherduck.md)

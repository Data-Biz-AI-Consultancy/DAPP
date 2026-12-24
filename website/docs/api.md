---
sidebar_position: 21
title: API overview
---

# API overview (HTTP today)

DAPP is the private brain for any AI. Any caller attaches here with `DAPP_API_KEY` and uses memories, ontology, the lake, skills, soul, state, and optional MotherDuck jobs. Credentials for Postgres, the lake, and MotherDuck stay inside DAPP.

Base URL (local): `http://localhost:8000`. Auth: `X-API-Key` or `Authorization: Bearer` with `DAPP_API_KEY`, except health probes. Interactive docs: `/docs` on the API process.

This page lists the **shipped** HTTP surface. Planned items are on the [roadmap](./roadmap.md). Remaining Face screens are NOW. DIKW Private Brain and artifacts are NEXT. MCP and hierarchical taxonomy are LATER. Those planned items are not live. Face Knowledge Explorer is at `/face`.

## Health (no key)

| Method | Path | Role |
|--------|------|------|
| `GET` | `/healthz` | Liveness |
| `GET` | `/readyz` | Lake `LAKE_S3_*` + pgvector memories |
| `GET` | `/face` | Face Knowledge Explorer shell (no key) |

## AI — memories

| Method | Path | Role |
|--------|------|------|
| `POST` | `/memory/ingest` | Upsert memories + embedding; optional `ontology_concepts` |
| `GET` | `/memory/search` | Cosine search; optional `category`, `taxonomy`, `concept`; response includes `grounding` |
| `GET` | `/memory/export` | Stream dump (`format=jsonl\|csv`) |
| `GET` | `/memory/knowledge-map` | Explorer map; no embeddings |
| `GET` | `/memory/{id}` | One memory; no embedding |
| `GET` | `/memory/{id}/neighbors` | Cosine neighbors and shared-concept memories |

## AI — ontology

| Method | Path | Role |
|--------|------|------|
| `POST` | `/ontology` | Upload one RDF file + `ontology_key` |
| `GET` | `/ontology` | List keys and metadata |
| `GET` | `/ontology/{key}` | Metadata |
| `GET` | `/ontology/{key}/export` | Download RDF (`format=turtle` default) |
| `DELETE` | `/ontology/{key}` | Remove vocab |
| `GET` | `/ontology/resolve` | Ground `query` to concepts; include mapped tables |
| `GET` | `/ontology/mappings` | List table → concept maps |
| `PUT` | `/ontology/mappings` | Upsert `{table, concept, owner?, authoritative?}` |
| `DELETE` | `/ontology/mappings/{table}` | Remove one mapping |

See [ontology](./features/ontology.md) for matching rules and clone notes.

## AI — skills

| Method | Path | Role |
|--------|------|------|
| `GET` | `/skills` | List name + description |
| `GET` | `/skills/search` | Semantic search → name, description, score |
| `POST` | `/skills/reindex` | Rebuild lake skill embeddings |
| `GET` | `/skills/download?all=true` | Zip of entire skills tree |
| `GET` | `/skills/{name}` | JSON files map |
| `GET` | `/skills/{name}/download` | Zip of skill package |
| `POST` | `/skills` | Upsert `{name, files}` + index sync |
| `DELETE` | `/skills/{name}` | Remove skill + index object |

## AI — state

| Method | Path | Role |
|--------|------|------|
| `PUT` | `/state/{namespace}/{key}` | Upsert `{ "value": ..., "ttl_seconds"?: int }` |
| `GET` | `/state/{namespace}/{key}` | Fetch one key |
| `DELETE` | `/state/{namespace}/{key}` | Delete one key |
| `GET` | `/state/export` | Backup export (`?namespace=` optional) |
| `GET` | `/state/{namespace}` | List keys; `?include_values=true` optional |

## AI — config (soul)

| Method | Path | Role |
|--------|------|------|
| `GET` | `/config/soul` | Fetch soul (404 if unset); optional `?instance_id=` |
| `PUT` | `/config/soul` | Upsert soul; optional `?instance_id=` |

## AI — backup (park-only)

| Method | Path | Role |
|--------|------|------|
| `POST` | `/backup` | Park-only upload (`kind=hermes` or legacy `vectordb`; reject `dapp`) |
| `GET` | `/backup` | List prefixes |

## Lake

| Method | Path | Role |
|--------|------|------|
| `GET` | `/lake/health` | S3 / Lakekeeper readiness |
| `PUT` | `/lake/objects` | Landing put |
| `POST` | `/lake/objects/json` | Small JSON put |
| `GET` | `/lake/objects` | List landing objects |
| `GET` | `/lake/objects/{key}` | Download |
| `POST` | `/lake/query` | Read-only DuckDB SQL |

## OLAP

| Method | Path | Role |
|--------|------|------|
| `GET` | `/run/ingest/sources` | Catalog of ingest `source` ids |
| `POST` | `/run/ingest` | Run one ingest source |
| `POST` | `/run/transform` | OLAP transform |
| `POST` | `/run/offload` | MotherDuck → lake |

Not mounted today: `/mcp` (MCP is planned and currently retired), ML routes, `POST /run/export`.

See [getting started](./getting-started.md) for auth smoke checks and [architecture](./architecture.md) for routing.

---
title: API
sidebar_label: API
---

# API

The HTTP API is the live integration path. Callers send `DAPP_API_KEY`. See [Authentication](./authentication.md).

Base URL (local): `http://localhost:8000`. Machine-readable spec: `http://localhost:8000/openapi.json`. Interactive docs: `http://localhost:8000/docs`. ReDoc: `http://localhost:8000/redoc`. Those OpenAPI URLs are public. After deploy, point any AI agent at `/openapi.json` and give it `DAPP_API_KEY` from the environment or a local uncommitted file. See [getting started](./getting-started.md).

This page lists the shipped HTTP surface. Feature pages keep the product detail. Planned items stay on the [roadmap](./roadmap.md) and are not live. [MCP](./mcp.md) is planned LATER.

Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Codex, Cursor, ChatGPT, n8n, local agents, and similar callers use this same API.

## Health, OpenAPI, and Face

| Method | Path | Role |
|--------|------|------|
| `GET` | `/healthz` | Liveness. No key |
| `GET` | `/readyz` | Lake `LAKE_S3_*` + pgvector memories. No key |
| `GET` | `/openapi.json` | OpenAPI spec. No key |
| `GET` | `/docs` | Swagger UI. No key |
| `GET` | `/redoc` | ReDoc. No key |
| `GET` | `/face` | DAPP Face shell. No key |

Face map data still sends `DAPP_API_KEY`.

## AI — memories

| Method | Path | Role |
|--------|------|------|
| `POST` | `/memory/ingest` | Upsert memories + embedding; optional `ontology_concepts` |
| `GET` | `/memory/search` | Cosine search; optional `category`, `taxonomy`, `concept`; response includes `grounding` |
| `GET` | `/memory/export` | Stream dump (`format=jsonl\|csv`) |
| `GET` | `/memory/knowledge-map` | Face memory map; no embeddings |
| `GET` | `/memory/{id}` | One memory; no embedding |
| `GET` | `/memory/{id}/neighbors` | Cosine neighbors and shared-concept memories |

See [private brain](./features/private-brain.md).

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

See [ontology](./features/ontology.md).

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

See [private lake](./features/private-lake.md) and [private analytics](./features/private-analytics.md).

## OLAP

| Method | Path | Role |
|--------|------|------|
| `GET` | `/run/ingest/sources` | Catalog of ingest `source` ids |
| `POST` | `/run/ingest` | Run one ingest source |
| `POST` | `/run/transform` | OLAP transform |
| `POST` | `/run/offload` | Warehouse → lake |

See [MotherDuck](./motherduck.md) under [Managed analytics](./managed-analytics.md).

Not mounted today: `/mcp`, ML routes, `POST /run/export`.

## Related

- [Integrations](./integrations.md)
- [Authentication](./authentication.md)
- [Managed analytics](./managed-analytics.md)
- [MotherDuck](./motherduck.md)
- [MCP](./mcp.md)
- [Getting started](./getting-started.md)

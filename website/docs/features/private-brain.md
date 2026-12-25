---
title: Private brain
---

# Private brain

Teach a fact once. Any AI can recall it on your machine.

That is the private brain: memories, plus the skills, soul, working state, and shared ontology an agent needs to keep going. Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Then Codex, Cursor, ChatGPT, n8n, local agents, and similar callers attach the same way.

[Ontology](./ontology.md) is part of this brain. [DIKW](./dikw.md) is the planned refinement ladder: lake files and tables as Data, memories as Information, skills and ontology as Knowledge, and Wisdom as curated Knowledge.

The lake multiplies the brain with files and tables it can see. Private analytics queries those tables on the machine. See [private lake](./private-lake.md) and [private analytics](./private-analytics.md).

## Routing

Hermes memories and similarity search live on dedicated pgvector Postgres only (`MEMORY_BACKEND=postgres`, `DATABASE_URL`). Skills, state, soul, ontology, and backups live on the lake under `hermes/{instance}/`. Memory is HTTP-only (`/memory/*`). MCP is planned and currently retired. ML routes are retired.

Production memory secret name: `POSTGRES_PASSWORD`. Production `dapp-db` is internal-only.

Callers use HTTP and `DAPP_API_KEY`. Database credentials stay inside DAPP. Attach details: [Authentication](../authentication.md) and [getting started](../getting-started.md).

`/readyz` needs pgvector (`DATABASE_URL`, compose-built from `POSTGRES_PASSWORD`) plus the lake.

OpenAPI tags: **AI** covers `/memory/*`, `/ontology/*`, `/skills/*`, `/state/*`, `/config/*`, and `POST|GET /backup`. Skills, state, soul, ontology, and backups are OpenAPI **AI**, not `/lake`.

## Memories

Ingest a memory, search by meaning, and export what you stored.

| Method | Path | Role |
|--------|------|------|
| `POST` | `/memory/ingest` | Write titled memories with a required embedding. Optional `ontology_concepts` |
| `GET` | `/memory/search` | Cosine search. Optional `category`, `taxonomy`, and `concept` filters. Response includes query `grounding` |
| `GET` | `/memory/export` | Stream dump (`format=jsonl` default, or `csv`) |
| `GET` | `/memory/knowledge-map` | Explorer map of embedding clusters, types, and memories |
| `GET` | `/memory/{id}` | One memory for the Face side panel |
| `GET` | `/memory/{id}/neighbors` | Cosine neighbors plus shared-concept memories |

Ingest body: `ingested_by`, `ingested_by_name`, and `items[]` (1–50). Each item requires `title`, `content`, and CoALA `taxonomy`: `episodic`, `semantic`, `procedural`, or `sensory`. Optional `category` is free-form. Optional `ontology_concepts` tags the memory. `embed` stays true.

Search query: required `query`; optional `limit` (1–50, default 8), `sources`, `category`, `taxonomy`, `concept`.

Live memories stay on pgvector. They are not lake files. Fresh re-ingest is the policy for a new instance. See [ontology](./ontology.md) for the vocabulary contract.

Browse the same memories in [DAPP Face Knowledge Explorer](./dapp-face.md) at `/face`.

## Skills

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

## State

| Method | Path | Role |
|--------|------|------|
| `PUT` | `/state/{namespace}/{key}` | Upsert `{ "value": ..., "ttl_seconds"?: int }` |
| `GET` | `/state/{namespace}/{key}` | Fetch one key |
| `DELETE` | `/state/{namespace}/{key}` | Delete one key |
| `GET` | `/state/export` | Backup export (`?namespace=` optional) |
| `GET` | `/state/{namespace}` | List keys; `?include_values=true` optional |

## Soul

| Method | Path | Role |
|--------|------|------|
| `GET` | `/config/soul` | Fetch soul (404 if unset); optional `?instance_id=` |
| `PUT` | `/config/soul` | Upsert soul; optional `?instance_id=` |

## Backup

Park uploads live on `/backup` (OpenAPI **AI**). Object keys stay under `hermes/{id}/…` on the lake.

| Method | Path | Role |
|--------|------|------|
| `POST` | `/backup` | Park-only upload (`kind=hermes` or legacy `vectordb`; reject `dapp`) |
| `GET` | `/backup` | List prefixes |

## Clone

Clone a Hermes instance per plane: `GET /memory/export`, `GET /ontology` plus export and mappings, `GET /state/export`, `GET /skills/download?all=true`, `GET /config/soul`. Park archives on `POST|GET /backup`. There is no lake↔MotherDuck backup plane.

## Planned

[DIKW](./dikw.md) Private Brain is planned NEXT. Lake files and tables are [Data](./dikw/data.md). Memories are [Information](./dikw/information.md). [Knowledge](./dikw/knowledge.md) is skills, ontology, and the knowledge graph. [Wisdom](./dikw/wisdom.md) is curated Knowledge. Source rows stay at their original level. Skills, ontology, the lake, and memories ship today. DIKW as the organizer stays NEXT.

There is no DIKW HTTP surface yet. Ingest, search, export, and Knowledge Explorer stay on the shipped `/memory` routes. Face DIKW layers wait for the NEXT DIKW ship.

Hierarchical taxonomy (domains, topics, tags) is planned LATER. It is a separate organizer from the shipped CoALA `taxonomy` field.

Not mounted today: `/mcp` (MCP is planned and currently retired) and ML routes.

## Related

- [Ontology](./ontology.md)
- [DIKW](./dikw.md)
- [Getting started](../getting-started.md)
- [Private lake](./private-lake.md)
- [Private analytics](./private-analytics.md)
- [Roadmap](../roadmap.md)

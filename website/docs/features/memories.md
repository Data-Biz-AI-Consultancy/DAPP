---
title: Memories, taxonomy, ontology
---

# Memories, taxonomy, and ontology

Hermes **memories** are centralized in dedicated pgvector Postgres (`dapp-db`, database `dapp`, schema `memories`). Callers use HTTP + `DAPP_API_KEY` only. Never share `DATABASE_URL`.

Skills, durable `/state` KV, and `/config/soul` stay on the lake. See [private lake](./private-lake.md).

## Shipped: pgvector `/memory`

| Method | Path | Role |
|--------|------|------|
| `POST` | `/memory/ingest` | Write titled memories into `memories.agent_memories` with a required embedding |
| `GET` | `/memory/search` | Cosine search (HNSW). Optional `category` and `taxonomy` filters |
| `GET` | `/memory/export` | Stream dump (`format=jsonl` default, or `csv`) |

Ingest body: `ingested_by`, `ingested_by_name`, and `items[]` (1–50). Each item requires `title` and `content`. Optional item `id` is a UUID. `embed` must stay true. Standalone `/memory/embed`, `/memory/distill`, and `/memory/episodic` are removed.

Search query: required `query`; optional `limit` (1–50, default 8), `sources`, `category`, `taxonomy`. Score is cosine similarity (`1 - distance`). Skills search is a different index: `GET /skills/search`.

Policy: fresh re-ingest. Do not migrate historical DB rows. Embedder is local (`all-mpnet-base-v2`, 768-d).

`MEMORY_BACKEND` defaults to `postgres`. `memory` is for unit tests only.

## Shipped: CoALA field (API detail)

Memory `category` is optional free-form (max 255).

Memory `taxonomy` is **required**: `episodic` | `semantic` | `procedural` | `sensory` (case-insensitive on ingest).

| Value | Meaning |
|-------|---------|
| `episodic` | What happened |
| `semantic` | What is true |
| `procedural` | How to act |
| `sensory` | Raw incoming data |

This field is the current API contract, not the planned hierarchical taxonomy.

## Planned: hierarchical taxonomy

**Planned.** Domains, topics, and tags for memories **and** artifacts. Not implemented on the current HTTP surface.

## Planned: ontology

**Planned.** Ontology support is not in the current API.

## Related

- [AI first](./ai-first.md)
- [API overview](../api.md)
- [Roadmap](../roadmap.md)

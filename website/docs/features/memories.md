---
title: Private brain
---

# Private brain

The private brain is what any AI attaches to. **Memories** are the recall layer: dedicated pgvector Postgres (`dapp-db`, database `dapp`, schema `memories`). Callers use HTTP + `DAPP_API_KEY` only. Never share `DATABASE_URL`.

Skills, durable `/state` KV, and `/config/soul` are brain citizens too. They live on the lake so the brain can keep procedures, working state, and identity beside the memories. See [private lake](./private-lake.md). The lake is the multiplier: files and tables the brain can see.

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

## Shipped: brain citizens on the lake

These stay on the lake under `hermes/{instance}/` and are part of the brain any AI can use:

| Surface | Role |
|---------|------|
| `/skills/*` | File-based procedures (`SKILLS_BACKEND=s3` default) |
| `/state/*` | Durable KV working state |
| `/config/soul` | Identity / soul document |
| `POST\|GET /backup` | Park-only archives |

Live memories stay on pgvector. They are not lake files.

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
- [Private lake](./private-lake.md)
- [API overview](../api.md)
- [Roadmap](../roadmap.md)

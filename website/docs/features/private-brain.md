---
title: Private brain
---

# Private brain

Teach a fact once. Any AI can recall it on your machine.

That is the private brain: memories, plus the skills, soul, and working state an agent needs to keep going. Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Then Codex, Cursor, ChatGPT, n8n, local agents, and similar callers attach the same way.

The lake multiplies the brain with files and tables it can see. Private analytics queries those tables on the machine. See [private lake](./private-lake.md) and [private analytics](./private-analytics.md).

## What you can do today

Ingest a memory, search by meaning, and export what you stored. Save a skill, a soul, or a state key when the agent needs more than recall.

Callers use HTTP and `DAPP_API_KEY`. Database credentials stay inside DAPP. Attach details: [AI first](./ai-first.md).

Shipped memory routes:

| Method | Path | Role |
|--------|------|------|
| `POST` | `/memory/ingest` | Write titled memories with a required embedding |
| `GET` | `/memory/search` | Cosine search. Optional `category` and `taxonomy` filters |
| `GET` | `/memory/export` | Stream dump (`format=jsonl` default, or `csv`) |

Ingest body: `ingested_by`, `ingested_by_name`, and `items[]` (1–50). Each item requires `title`, `content`, and CoALA `taxonomy`: `episodic`, `semantic`, `procedural`, or `sensory`. Optional `category` is free-form. `embed` stays true.

Search query: required `query`; optional `limit` (1–50, default 8), `sources`, `category`, `taxonomy`.

Skills, state, soul, and park backups live on the lake under `hermes/{instance}/`:

| Surface | Role |
|---------|------|
| `/skills/*` | File-based procedures |
| `/state/*` | Durable KV working state |
| `/config/soul` | Identity / soul document |
| `POST\|GET /backup` | Park-only archives |

Live memories stay on pgvector. They are not lake files. Fresh re-ingest is the policy for a new instance.

## Planned

Hierarchical taxonomy (domains, topics, tags) and ontology are planned. They are separate from the shipped CoALA `taxonomy` field.

## Related

- [AI first](./ai-first.md)
- [Private lake](./private-lake.md)
- [Private analytics](./private-analytics.md)
- [API overview](../api.md)
- [Roadmap](../roadmap.md)

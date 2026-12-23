---
name: dapp-lake-memory
description: >-
  Use this skill when working on DAPP lake-backed Hermes memories: hermes/{instance}/memories
  (staging, embeddings, facts, events), /memory ingest search export, durable
  /state KV, /config/soul, DuckDB cosine search, or fresh lake re-ingest (no historical migrate).
---

# DAPP Lake Memories (Hermes)

Agent durable data lives on the private lake under `hermes/{HERMES_INSTANCE_ID}/`.
Memories, state, and soul are lake objects — not Postgres. Fresh re-ingest only
(do not migrate historical rows from retired stores).

## Layout

```text
hermes/{instance}/
  config/soul.json
  state/{namespace}/{key}.json
  memories/staging/{content_hash}.json
  memories/embeddings/{source}/{id}.json   # content + float[] embedding
  memories/facts/{id}.json
  memories/events/{id}.json
  skills/{name}/…                          # see dapp-skills
  skills/_embeddings/{name}.json           # skill search index
  backups/{ts}/…                           # POST /backup park-only
```

Helpers: [`src/ai/hermes_layout.py`](../../../src/ai/hermes_layout.py), store: [`src/ai/memory/lake_store.py`](../../../src/ai/memory/lake_store.py).

## Memory API

Router: [`src/api/routes/memory.py`](../../../src/api/routes/memory.py) (`X-API-Key`).

| Method | Path | Role |
|--------|------|------|
| `POST` | `/memory/ingest` | Upsert staging (+ optional embed via `embed: true`) |
| `GET` | `/memory/search` | DuckDB/Python cosine over lake embeddings |
| `GET` | `/memory/export` | Stream dump (`format=jsonl|csv`, `tables=…`) |

Standalone `/memory/embed`, `/memory/distill`, and `/memory/episodic` job endpoints are **removed** (no current use case). Embed-on-ingest remains via `embed: true` on `POST /memory/ingest`.

Allowlisted sources (`MEMORY_SOURCES`): `agent_memories` only. Embedder stays local (`all-mpnet-base-v2`, 768-d); vectors persist as JSON on the lake.

## State + soul

| Surface | Lake path | Backend env |
|---------|-----------|-------------|
| `/state/*` | `hermes/{id}/state/{ns}/{key}.json` | `STATE_KV_BACKEND=lake` (default) |
| `/config/soul` | `hermes/{id}/config/soul.json` | `CONFIG_SOUL_BACKEND=lake` (default) |

`/config/*` is OpenAPI tag **AI** with `/memory/*`, `/skills/*`, and `/state/*` (paths stay `/config`). Use `*=memory` for unit tests.

## Search

[`src/ai/search/cosine.py`](../../../src/ai/search/cosine.py) ranks lake embedding objects (DuckDB `list_cosine_similarity` with Python fallback). Skills search uses `hermes/.../skills/_embeddings/`.

**Planned:** restore PG Vector for memories and similarity search, and add ontology / taxonomy support. Current search stays lake/DuckDB until that work lands.

## Fresh re-ingest policy

- No migrate from historical `m_*` or retired Postgres memory stores.
- Re-ingest via `POST /memory/ingest` (and skills upsert/reindex).
- Clone via per-plane exports (`/memory/export`, `/state/export`, `/skills/download`, `/config/soul`); park archives on `/backup`.

## Related

- Lake zones + park uploads: [dapp-private-lake](../dapp-private-lake/SKILL.md)
- Skills packages: [dapp-skills](../dapp-skills/SKILL.md)
- Auth: [dapp-api-auth](../dapp-api-auth/SKILL.md)

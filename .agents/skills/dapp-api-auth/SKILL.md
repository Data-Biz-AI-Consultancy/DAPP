---
name: dapp-api-auth
description: >-
  Use this skill when wiring or debugging DAPP HTTP auth: DAPP_API_KEY via X-API-Key
  and/or Authorization Bearer, public /healthz vs /readyz (lake + pgvector), protected routers
  (/memory, /ontology, /run, /skills, /state, /config, /lake, /backup), and the caller contract for
  n8n / CDB and other HTTP clients (API-only, no shared DB credentials).
---

# DAPP API Authentication & Caller Contract

DAPP is the private brain for any AI. Callers reach that brain over this authenticated HTTP API.

**Shipped:** authenticated HTTP for Hermes, Claude, Codex, Cursor, ChatGPT, n8n, local agents, and other HTTP clients. Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Face Knowledge Explorer is live at `/face`; static Face files are public, and map data calls still send `DAPP_API_KEY`. **NOW, not live:** remaining Face screens. **NEXT, not live:** DIKW Private Brain. **LATER, not live:** MCP. Current code has no `/mcp` route; callers use the HTTP paths below.

## Auth dependency

Implementation: [`src/api/auth.py`](../../../src/api/auth.py).

- Headers: `X-API-Key` and/or `Authorization: Bearer <DAPP_API_KEY>`
- Expected value: env `DAPP_API_KEY`
- Mismatch / missing → `401`
- Never log the key value; never commit real keys

## Route protection

App entry: [`src/api/main.py`](../../../src/api/main.py).

| Surface | Auth | Notes |
|---------|------|--------|
| `GET /healthz` | **None** | Liveness |
| `GET /readyz` | **None** | Lake `LAKE_S3_*` configured and pgvector memories reachable |
| `/face`, `/face/` | **None** | Static Face Knowledge Explorer shell |
| `/memory/*` | Required | pgvector Hermes memories, including knowledge-map |
| `/ontology/*` | Required | Operator RDF vocabulary, resolve, lake-table mappings |
| `/skills/*` | Required | Skill packages (default `SKILLS_BACKEND=s3`) |
| `/state/*` | Required | Lake KV (`/state/export` included) |
| `/config/*` | Required | Lake soul |
| `/backup` | Required | Park-only Hermes archive upload / list (OpenAPI **AI**) |
| `/lake/*` | Required | Objects, query, lake health |
| `/run/*` | Required | MotherDuck ingest/transform/offload |

OpenAPI tags: **OLAP** (`/run/*`), **Lake** (`/lake/*`), **AI** (`/memory/*`, `/ontology/*`, `/skills/*`, `/state/*`, `/config/*`, `POST|GET /backup`), **health** (`/healthz`, `/readyz`). Paths stay stable for n8n.

Operations publish agent-oriented `summary` + `description` (auth, when-to-use vs related routes, key fields, success/errors, ownership). See [`src/api/main.py`](../../../src/api/main.py) `OPENAPI_TAGS` and route modules under [`src/api/routes/`](../../../src/api/routes/).

## Caller contract (n8n, CDB, others)

1. **HTTP only** — no shared Postgres or MotherDuck credentials for DAPP-owned planes.
2. Send `X-API-Key` or Bearer on every non-health request.
3. Prefer stable paths:
   - Memory: `/memory/ingest`, `/memory/search`, `/memory/export`, `/memory/knowledge-map`, `/memory/{id}`, `/memory/{id}/neighbors`
   - Ontology: `/ontology`, `/ontology/resolve`, `/ontology/mappings`, `/ontology/{key}/export`
   - Skills: `GET/POST /skills`, `GET /skills/search`, `POST /skills/reindex`, `GET /skills/download?all=true`, …
   - State: `PUT/GET/DELETE /state/{namespace}/{key}`, `GET /state/export`, `GET /state/{namespace}`
   - Config: `GET/PUT /config/soul`
   - Lake: `PUT /lake/objects`, `POST /lake/objects/json`, `POST /lake/query`
   - AI clone/export: `/memory/export`, `/ontology` + `/ontology/{key}/export` + `/ontology/mappings`, `/state/export`, `/skills/download`, `/config/soul`
   - AI park: `POST|GET /backup` (`hermes` or legacy `vectordb` park; **reject `kind=dapp`**)
   - OLAP: `GET /run/ingest/sources`, `POST /run/ingest`, `POST /run/transform`, `POST /run/offload` (MD → lake; not Hermes park-upload)
4. Do not give callers raw `LAKE_S3_*` credentials.

### Smoke checks

```bash
curl http://localhost:8000/healthz
curl http://localhost:8000/readyz
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8000/run/ingest/sources
```

Production: keep `DAPP_API_KEY` in sync between DAPP and every caller.

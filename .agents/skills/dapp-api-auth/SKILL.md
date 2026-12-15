---
name: dapp-api-auth
description: >-
  Use this skill when wiring or debugging DAPP HTTP auth: DAPP_API_KEY via X-API-Key
  and/or Authorization Bearer, public /healthz vs protected routers (/memory, /run,
  /skills, /state, /config, /backup, /lake), and the caller contract for Jager n8n / CDB
  clients (API-only, no shared DB credentials).
---

# DAPP API Authentication & Caller Contract

## Auth dependency

Implementation: [`src/api/auth.py`](../../../src/api/auth.py).

- Headers: `X-API-Key` and/or `Authorization: Bearer <DAPP_API_KEY>` (either match is enough)
- Expected value: env `DAPP_API_KEY` (must be non-empty; otherwise `500` with “not configured”)
- Mismatch / missing → `401` “Invalid or missing X-API-Key”
- Never log the key value; never commit real keys (local placeholder in [`.env.example`](../../../.env.example))
- OpenAPI / Swagger exposes both schemes via Authorize on `/docs`

## Route protection

App entry: [`src/api/main.py`](../../../src/api/main.py).

| Surface | Auth | Notes |
|---------|------|--------|
| `GET /healthz` | **None** | Liveness / smoke |
| `GET /readyz` | **None** | Readiness (VectorDB) |
| `/memory/*` | Required | Router-level `Depends(require_api_key)` |
| `/skills/*` | Required | File-based skill packages (list/get/upsert/download/delete/search/reindex) |
| `/state/*` | Required | Durable agent working-memory KV (`state.agent_kv` on memories DB) |
| `/config/*` | Required | Durable agent soul / system-prompt (`config.soul` on memories DB) |
| `/backup/*` | Required | Export-phase archive assemble + lake upload (`POST /backup/create`) |
| `/lake/*` | Required | Private lake (backups, landing objects, query); same auth as `/skills` |
| `/run/*` | Required | Ingest, transform, export |

## Caller contract (n8n, CDB, others)

1. **HTTP only** — no shared Postgres or MotherDuck credentials with Jager or CDB for DAPP-owned planes.
2. Send `X-API-Key: $DAPP_API_KEY` or `Authorization: Bearer $DAPP_API_KEY` on every non-health request.
3. Base URL (local): `http://localhost:8000` (compose maps host `8000` → container `8000`).
4. Prefer stable paths:
   - Memory: `/memory/ingest`, `/memory/embed`, `/memory/search`, `/memory/distill`, `/memory/episodic`, `/memory/export`
   - Skills: `GET/POST /skills`, `GET /skills/search`, `POST /skills/reindex`, `GET /skills/download?all=true`, `GET/DELETE /skills/{name}`, `GET /skills/{name}/download`
   - State: `PUT/GET/DELETE /state/{namespace}/{key}`, `GET /state/export`, `GET /state/{namespace}`
   - Config: `GET/PUT /config/soul` (optional `?instance_id=`; default `HERMES_INSTANCE_ID` or `default`)
   - Backup: `POST /backup/create` (server restore OUT OF SCOPE — client-side Clone)
   - Lake: `/lake/backups`, `/lake/objects`, `/lake/query` (see [dapp-private-lake](../dapp-private-lake/SKILL.md))
   - OLAP: `GET /run/ingest/sources`, `POST /run/ingest`, `POST /run/transform`, `POST /run/export`
5. CDB sync into MotherDuck is initiated **from DAPP** (`POST /run/ingest` with `source=cdb` calling `CDB_SERVICE_URL` + `CDB_API_KEY`), not by granting CDB MotherDuck access. Do not give callers raw `LAKE_S3_*` credentials.

### Smoke checks

```bash
curl http://localhost:8000/healthz
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8000/run/ingest/sources
```

Production: `DAPP_API_KEY` must be the **same** GitHub secret on Jager-Deployment for both `dapp-api` and n8n. After rotating it, redeploy **Jager + DAPP** together — a DAPP-only deploy leaves n8n on the old key (`401 Invalid or missing X-API-Key`).

## Adding a protected route

1. Put the handler on a router (or reuse an existing one).
2. Attach `dependencies=[Depends(require_api_key)]` at `include_router` time (preferred) or per-route.
3. Do **not** leave new operational endpoints on `/healthz`-style public access.
4. Update this skill and root [`AGENTS.md`](../../../AGENTS.md) if the public vs protected surface changes.

Related: [dapp-data-plane](../dapp-data-plane/SKILL.md), [dapp-motherduck-olap](../dapp-motherduck-olap/SKILL.md), [dapp-vector-memory](../dapp-vector-memory/SKILL.md), [dapp-skills](../dapp-skills/SKILL.md), [dapp-private-lake](../dapp-private-lake/SKILL.md).

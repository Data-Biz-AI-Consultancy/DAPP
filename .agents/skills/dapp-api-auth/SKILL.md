---
name: dapp-api-auth
description: >-
  Use this skill when wiring or debugging DAPP HTTP auth: DAPP_API_KEY via X-API-Key
  and/or Authorization Bearer, public /healthz vs protected routers (/memory, /run, /mcp),
  and the caller contract for Jager n8n / CDB / MCP clients (API-only, no shared DB credentials).
---

# DAPP API Authentication & Caller Contract

## Auth dependency

Implementation: [`src/api/auth.py`](../../../src/api/auth.py).

- Headers: `X-API-Key` and/or `Authorization: Bearer <DAPP_API_KEY>` (either match is enough)
- Expected value: env `DAPP_API_KEY` (must be non-empty; otherwise `500` with “not configured”)
- Mismatch / missing → `401` “Invalid or missing X-API-Key”
- Never log the key value; never commit real keys (local placeholder in [`.env.example`](../../../.env.example))

## Route protection

App entry: [`src/api/main.py`](../../../src/api/main.py).

| Surface | Auth | Notes |
|---------|------|--------|
| `GET /healthz` | **None** | Liveness / smoke |
| `/memory/*` | Required | Router-level `Depends(require_api_key)` |
| `/run/*` | Required | OLAP + connectors + dbt triggers |
| `/mcp` | Required | Middleware accepts the same key (header or Bearer) |

## Caller contract (n8n, CDB, others)

1. **HTTP only** — no shared Postgres or MotherDuck credentials with Jager or CDB for DAPP-owned planes.
2. Send `X-API-Key: $DAPP_API_KEY` or `Authorization: Bearer $DAPP_API_KEY` on every non-health request (including `/mcp`).
3. Base URL (local): `http://localhost:8002` (compose maps host `8002` → container `8000`).
4. Prefer stable paths:
   - Memory: `/memory/embed` and `/memory/search` (distill/episodic still stubs); staging via `/run/connectors`
   - MCP: `/mcp` (streamable HTTP). See [dapp-mcp](../dapp-mcp/SKILL.md).
   - OLAP / connectors: `/run/ingest/{pipeline}`, `/run/connectors/*`, `/run/dbt_build`, …
5. CDB sync into MotherDuck is initiated **from DAPP** (`ingest_cdb` calling `CDB_SERVICE_URL` + `CDB_API_KEY`), not by granting CDB MotherDuck access.

### Smoke checks

```bash
curl http://localhost:8002/healthz
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8002/run/pipelines
```

Production: `DAPP_API_KEY` must be the **same** GitHub secret on Jager-Deployment for both `dapp-api` and n8n. After rotating it, redeploy **Jager + DAPP** together — a DAPP-only deploy leaves n8n on the old key (`401 Invalid or missing X-API-Key`). Deploy smoke tests cover `/run/pipelines` auth and an n8n→dapp-api cross-check.

## Adding a protected route

1. Put the handler on a router (or reuse an existing one).
2. Attach `dependencies=[Depends(require_api_key)]` at `include_router` time (preferred) or per-route.
3. Do **not** leave new operational endpoints on `/healthz`-style public access.
4. Update this skill and root [`AGENTS.md`](../../../AGENTS.md) if the public vs protected surface changes.

Related: [dapp-data-plane](../dapp-data-plane/SKILL.md), [dapp-motherduck-olap](../dapp-motherduck-olap/SKILL.md), [dapp-vector-memory](../dapp-vector-memory/SKILL.md).

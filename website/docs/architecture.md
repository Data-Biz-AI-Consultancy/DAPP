---
sidebar_position: 4
title: Architecture and routing
---

# Architecture and routing

DAPP owns the private data lake, dedicated pgvector memories Postgres (`dapp-db`), the MotherDuck control plane, file-based agent skills on the lake (`SKILLS_BACKEND=s3` default), Hermes lake planes under `hermes/{instance}/`, and the public HTTP API for those planes.

Other apps interact **only** via authenticated HTTP (`X-API-Key` or `Authorization: Bearer`). No shared DB credentials with callers.

## Locked routing

| Data class | Destination |
|------------|-------------|
| Default analytics / CRM sync | MotherDuck via `/run/*` |
| PII / sensitive tabular | Lake `raw/` → promote to `warehouse/` |
| Hermes memories + similarity search | Dedicated pgvector Postgres only (`MEMORY_BACKEND=postgres`, `DATABASE_URL`) |
| Hermes skills / state / soul / backups | Lake `hermes/{instance}/…` only (not MotherDuck, not ops Postgres) |

There is **no** lake↔MotherDuck backup plane. Clone a Hermes instance via per-plane AI exports (`/memory/export`, `/state/export`, `/skills/download`, `/config/soul`) and park archives on `POST|GET /backup`.

## Ownership boundary

DAPP does **not** own n8n orchestration, the CDB CRM product surface, or caller application workflows.

Memory is HTTP-only (`/memory/*`) on pgvector. MCP is planned for the product and currently retired in code. ML routes are retired.

## OpenAPI tags

| Tag | Paths |
|-----|--------|
| **OLAP** | `/run/*` |
| **Lake** | `/lake/*` |
| **AI** | `/memory/*`, `/skills/*`, `/state/*`, `/config/*`, `POST\|GET /backup` |
| **health** | `/healthz`, `/readyz` |

Park uploads live on `/backup` (OpenAPI **AI**). Object keys stay under `hermes/{id}/…` on the lake.

## Planes in this docs set

- [Memories](./features/memories.md)
- [AI first](./features/ai-first.md)
- [Private lake](./features/private-lake.md)
- [MotherDuck](./features/motherduck.md)
- [API overview](./api.md)

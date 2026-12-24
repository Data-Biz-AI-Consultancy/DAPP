---
sidebar_position: 20
title: Architecture and routing
---

# Architecture and routing

DAPP is the private brain for any AI. It owns the private data lake, dedicated pgvector memories Postgres (`dapp-db`), the optional MotherDuck control plane, file-based agent skills on the lake (`SKILLS_BACKEND=s3` default), Hermes lake planes under `hermes/{instance}/`, and the public HTTP API for those planes.

Other apps interact **only** via authenticated HTTP (`X-API-Key` or `Authorization: Bearer`). No shared DB credentials with callers.

## Product loop

1. Files and tables land on the private lake. That is what the brain can see.
2. Memories live on pgvector. Skills, soul, state, and ontology live on the lake as brain citizens.
3. Any AI attaches over HTTP with `DAPP_API_KEY`. MCP is planned.
4. The AI searches memories and queries the lake with DuckDB.
5. Optional: attach MotherDuck. Ingest and transform run through `/run/*`. Offload writes warehouse results to `raw/olap-offload/{ts}/`. The brain then reads those results on the lake.

DAPP Face Knowledge Explorer is the human window over pgvector memories. HTTP remains the caller contract. Remaining Face screens are NOW. DIKW Private Brain is NEXT.

## Locked routing

| Data class | Destination |
|------------|-------------|
| Default analytics / CRM sync | MotherDuck via `/run/*` |
| PII / sensitive tabular | Lake `raw/` → promote to `warehouse/` |
| Hermes memories + similarity search | Dedicated pgvector Postgres only (`MEMORY_BACKEND=postgres`, `DATABASE_URL`) |
| Hermes skills / state / soul / ontology / backups | Lake `hermes/{instance}/…` only (not MotherDuck, not ops Postgres) |

Private-machine default for files already on the lake is DuckDB (`POST /lake/query`). MotherDuck is the optional DWH attach. After offload, warehouse copies live on the lake for the brain.

There is **no** lake↔MotherDuck backup plane. Clone a Hermes instance via per-plane AI exports (`/memory/export`, `/ontology` + export + mappings, `/state/export`, `/skills/download`, `/config/soul`) and park archives on `POST|GET /backup`.

## Ownership boundary

DAPP does **not** own n8n orchestration, the CDB CRM product surface, or caller application workflows.

Memory is HTTP-only (`/memory/*`) on pgvector. MCP is planned for the product and currently retired in code. ML routes are retired.

## OpenAPI tags

| Tag | Paths |
|-----|--------|
| **OLAP** | `/run/*` |
| **Lake** | `/lake/*` |
| **AI** | `/memory/*`, `/ontology/*`, `/skills/*`, `/state/*`, `/config/*`, `POST\|GET /backup` |
| **health** | `/healthz`, `/readyz` |

Park uploads live on `/backup` (OpenAPI **AI**). Object keys stay under `hermes/{id}/…` on the lake.

## Planes in this docs set

- [Private brain](./features/private-brain.md)
- [Ontology](./features/ontology.md)
- [Private lake](./features/private-lake.md)
- [Private analytics](./features/private-analytics.md)
- [DAPP Face](./features/dapp-face.md)
- [Managed analytics](./features/managed-analytics.md)
- [AI first](./features/ai-first.md)
- [API overview](./api.md)

---
sidebar_position: 1
title: Intro
---

# DAPP (Data App)

DAPP is an open-source, privately hostable data control plane. Other apps talk to it only over authenticated HTTP.

**Shipped** surfaces today:

- **pgvector memories** — dedicated Postgres (`dapp-db`) for `/memory` ingest, search, and export
- **Private lake** — SeaweedFS, R2, or S3 for PII landing (`raw/`), Iceberg (`warehouse/`), and Hermes **skills / state / soul / backups**
- **MotherDuck control plane** — default analytics via dlt ingest, OLAP transform, and lake offload (`/run/*`)
- **Authenticated HTTP API** — `X-API-Key` or `Authorization: Bearer` with `DAPP_API_KEY`

**Planned:** hierarchical taxonomy, ontology, MCP, lake artifacts, DAPP Face UI, and a deeper DWH control plane. See the [roadmap](./roadmap.md).

DAPP Face is the brand mascot. The product name is DAPP. See the [design gallery](./design.md) for the primary mark and expression variants.

## Key features

| Plane | Status | Notes |
|-------|--------|--------|
| Memories, CoALA taxonomy field | Shipped | Required `taxonomy`: `episodic` \| `semantic` \| `procedural` \| `sensory`. Optional free-form `category`. |
| Hierarchical taxonomy / ontology | Planned | Domains, topics, and tags for memories and artifacts; ontology later. |
| AI-first HTTP | Shipped | Callers never receive DB or lake credentials. |
| MCP | Planned | Currently retired. Memory stays HTTP-only. |
| Lake artifacts | Planned | Inspired by [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts), stored on the private lake. |
| Private lake + DuckDB | Shipped | `POST /lake/query`; local DuckDB UI on port `4213`. |
| MotherDuck `/run/*` | Shipped | `/run/ingest`, `/run/transform`, `/run/offload`. Deeper DWH TBD. |
| DAPP Face UI | Planned | Operator/agent UI. Not in the current tree. |

## What DAPP does not own

- n8n orchestration and caller workflows
- CDB CRM UI/API (DAPP only syncs CDB → MotherDuck via `source=cdb`)
- Shared database credentials with callers

## Next

- [Getting started](./getting-started.md) — compose, auth, health
- [Architecture](./architecture.md) — locked routing rules
- [API overview](./api.md) — HTTP surface today

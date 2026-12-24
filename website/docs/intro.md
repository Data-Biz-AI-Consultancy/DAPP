---
sidebar_position: 1
title: Intro
---

# DAPP (Data App)

DAPP is the private brain for any AI. Open source. Runs on your machine.

Teach a memory, drop a file on the private lake, and attach Claude, Cursor, or any HTTP client. The brain remembers. The lake is what that brain can see: files, tables, skills, and later artifacts. Callers talk to DAPP only over authenticated HTTP.

Who DAPP is for: [ICP](./icp.md). Why it wins: [USP](./usp.md).

## The demo loop

This is the loop DAPP is built for. Today a human or an AI drives it over HTTP. DAPP Face is the planned human window over the same API.

1. Drop a CSV, Parquet, or export onto the private lake (`PUT /lake/objects` under `raw/`).
2. Teach a fact (`POST /memory/ingest`) and, if you want, save a skill or soul.
3. Attach any AI with `DAPP_API_KEY`. HTTP is live today. MCP is planned.
4. The AI searches memories (`GET /memory/search`) and queries the lake (`POST /lake/query`).
5. Optional: attach MotherDuck, run `/run/*`, and offload warehouse results home to `raw/olap-offload/{ts}/` so the brain can see them.

Unplug the network. The private-machine core is lake + pgvector. MotherDuck is an optional DWH attach.

## Shipped surfaces today

- **Private brain** — dedicated pgvector Postgres (`dapp-db`) for `/memory` ingest, search, and export. Skills, soul, and state live on the lake as brain citizens.
- **Private lake** — SeaweedFS, R2, or S3 for PII landing (`raw/`), Iceberg (`warehouse/`), Hermes **skills / state / soul / backups**, and DuckDB query (`POST /lake/query`).
- **Authenticated HTTP API** — `X-API-Key` or `Authorization: Bearer` with `DAPP_API_KEY`. Callers never receive DB or lake credentials.
- **Optional MotherDuck attach** — ingest, transform, and lake offload (`/run/*`) when you want managed warehouse scale.

**Planned:** MCP attach, deeper lake demo processing, DAPP Face UI, lake artifacts, hierarchical taxonomy, ontology, and a deeper DWH control plane. See the [roadmap](./roadmap.md).

DAPP Face is the brand mascot. The product name is DAPP. See the [design gallery](./design.md) for the primary mark and expression variants.

## Key features

| Plane | Status | Notes |
|-------|--------|--------|
| Private brain (memories, CoALA taxonomy field) | Shipped | Required `taxonomy`: `episodic` \| `semantic` \| `procedural` \| `sensory`. Optional free-form `category`. Skills / soul / state are brain citizens on the lake. |
| Hierarchical taxonomy / ontology | Planned | Domains, topics, and tags for memories and artifacts; ontology later. |
| AI-first HTTP attach | Shipped | Any AI can attach with `DAPP_API_KEY`. Callers never receive DB or lake credentials. |
| MCP | Planned | Currently retired. Memory stays HTTP-only. |
| Lake artifacts | Planned | Inspired by [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts), stored on the private lake. |
| Private lake + DuckDB | Shipped | What the brain can see. `POST /lake/query`; local DuckDB UI on port `4213`. |
| MotherDuck `/run/*` | Shipped | Optional DWH attach: `/run/ingest`, `/run/transform`, `/run/offload`. Private default analytics is lake + DuckDB. |
| DAPP Face UI | Planned | Human window over the same authenticated API. Not in the current tree. |

## What DAPP does not own

- n8n orchestration and caller workflows
- CDB CRM UI/API (DAPP only syncs CDB → MotherDuck via `source=cdb`)
- Shared database credentials with callers

## Next

- [Getting started](./getting-started.md) — compose, auth, health
- [ICP](./icp.md) — who DAPP is for
- [USP](./usp.md) — why DAPP wins
- [Architecture](./architecture.md) — locked routing rules and the product loop
- [API overview](./api.md) — HTTP surface today

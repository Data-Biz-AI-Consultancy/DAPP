---
sidebar_position: 9
title: Unique selling points
---

# Unique selling points

This page is the public copy of the repo USP. The source of truth is `USP.md` at the repository root.

DAPP is the private brain for any AI. Open source. Runs on your machine. See the matching [ICP](./icp.md).

## Private brain

The killer feature is a private brain for any AI.

That brain holds:

- **Memories** on dedicated pgvector Postgres (`/memory` ingest, search, and export), with a required CoALA `taxonomy` field (`episodic`, `semantic`, `procedural`, `sensory`)
- **Skills** as file-based packages on the lake (`/skills`, default `SKILLS_BACKEND=s3`)
- **Soul** on the lake (`/config/soul`)
- **State** as durable KV on the lake (`/state`)
- **Local embeddings** loaded by DAPP for memory search and skill discovery

Any AI or HTTP caller uses that brain through the authenticated API. Claude, Cursor, a local agent, n8n, or CDB all talk the same HTTP contract. MCP is planned; memory stays HTTP-only today. See [memories](./features/memories.md) and [AI first](./features/ai-first.md).

## Lake multiplier

The lake multiplies the brain. Files, tables, and skills sit on storage the operator owns, and the brain can see them through DAPP.

Shipped today:

- Private lake on SeaweedFS locally, or R2 / S3 via `LAKE_S3_*`
- DuckDB query over that lake (`POST /lake/query`)
- Skills on `hermes/{instance}/skills/`
- Landing under `raw/`, warehouse tables under `warehouse/`

Planned later: artifacts on the lake, DAPP’s take on [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts), so the brain can also see those working files.

The private default for analytics is lake plus DuckDB. Attach a warehouse only when the job needs one. See [private lake](./features/private-lake.md).

## 100% private, private-machine hosting

DAPP is built to run on a machine you control: a laptop, a lab box, or a privately hosted server.

The local stack is Docker Compose: API, dedicated pgvector Postgres, private lake, and optional DuckDB UI. Production operators pull a pinned GHCR image and inject secrets at deploy time. `/readyz` checks the lake and pgvector memories before callers depend on them.

PII and sensitive tabular data land on the lake under `raw/` and promote to `warehouse/`. Memories stay on the dedicated pgvector Postgres. Skills, soul, state, and backups stay on `hermes/{instance}/`.

## Open source

DAPP is MIT licensed and privately hostable. The product repo publishes GHCR images. Operators deploy a pinned `vX.Y.Z` tag. Public docs: [https://data-biz-ai-consultancy.github.io/DAPP/](https://data-biz-ai-consultancy.github.io/DAPP/).

## Credentials stay inside DAPP

Callers send `DAPP_API_KEY` via `X-API-Key` or `Authorization: Bearer`. They never receive Postgres, lake, or MotherDuck credentials.

DAPP owns `DATABASE_URL`, `LAKE_S3_*`, optional `MOTHERDUCK_TOKEN`, and optional `SOURCE_DATABASE_URL`. Other apps interact only through authenticated HTTP. `/healthz` and `/readyz` stay public. Every product route requires the API key.

## MotherDuck as optional attach

MotherDuck is an optional warehouse attach. Shipped `/run/*` covers ingest, transform, and offload.

- `POST /run/ingest` pulls sources into MotherDuck
- `POST /run/transform` runs OLAP transforms
- `POST /run/offload` brings warehouse results home to the lake under `raw/olap-offload/{ts}/`

Day-to-day private work stays on the lake plus DuckDB. When a job needs MotherDuck, results return to the lake the brain can see. A deeper warehouse control plane remains planned. See [MotherDuck](./features/motherduck.md).

## Face as the planned human window

DAPP Face the mascot is shipped. DAPP Face the product UI is planned.

The planned Face is a simple human window over the same authenticated API: memories, skills, soul, state, lake, and optional warehouse jobs. It is not live. Until Face ships, people use HTTP, Swagger `/docs`, and local tools. See [design](./design.md) and the [roadmap](./roadmap.md).

## Shipped vs planned

Shipped today: pgvector memories with CoALA `taxonomy`, authenticated HTTP API, private lake plus DuckDB, and MotherDuck `/run/*` as optional attach.

Planned, not live: MCP, artifacts, hierarchical taxonomy, ontology, and DAPP Face UI.

## Next

- [ICP](./icp.md) — who DAPP is for
- [Intro](./intro.md) — product scope
- [Getting started](./getting-started.md) — compose, auth, health
- [Roadmap](./roadmap.md) — shipped vs planned

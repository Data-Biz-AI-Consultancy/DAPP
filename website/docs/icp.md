---
sidebar_position: 8
title: Ideal customer profile
---

# Ideal customer profile

This page is the public copy of the repo ICP. The source of truth is `ICP.md` at the repository root.

DAPP is the private brain for any AI. Open source. Runs on your machine. See the matching [USP](./usp.md).

## Primary

Builders running Claude, Cursor, or a local agent who refuse vendor memory and vendor file stores.

They already have a model. They want that model to remember, follow skills, keep a soul, and keep durable state on a machine they control. They send requests through DAPP’s authenticated HTTP API. Memories live on dedicated pgvector Postgres with the required CoALA `taxonomy` field (`episodic`, `semantic`, `procedural`, `sensory`). Skills, soul, and state live on a private lake they own.

The brain is the product they came for. The lake is the multiplier: files, tables, and skills the brain can see today. Artifacts on that lake are planned for later.

## Secondary

A small team hosting that brain and lake on one private box.

They share one DAPP instance: the same memories, skills, soul, state, and lake. Each caller still talks HTTP with `DAPP_API_KEY`. Database, lake, and optional warehouse credentials stay inside DAPP. The box can be a laptop, a lab machine, or a privately hosted server. Local compose uses SeaweedFS for the lake and DuckDB for query. The same stack points at R2 or S3 when the team wants an object store they control.

DAPP Face the mascot is shipped. DAPP Face the human window over the same authenticated API is planned. Until that UI lands, the team operates DAPP through HTTP, Swagger `/docs`, and local tools such as the DuckDB UI.

## Existing wedge

n8n and CDB callers already talk to DAPP on the authenticated HTTP API.

Those callers stay in their own products. n8n keeps orchestration. CDB keeps the CRM surface. DAPP stores memories, skills, soul, state, lake objects, and optional MotherDuck jobs, and it answers with `X-API-Key` or `Authorization: Bearer`. Callers never receive `DATABASE_URL`, `LAKE_S3_*`, or MotherDuck tokens.

That wedge is live today: authenticated HTTP, pgvector memories, private lake plus DuckDB, and MotherDuck `/run/*` as an optional warehouse attach. MCP remains planned. Current code has no `/mcp` route.

## Who DAPP is not for

DAPP is for people who want a private brain and a private lake they can host.

DAPP is not for:

- People shopping for a hosted chat app.
- People shopping for a generic BI suite.

Hosted chat products keep the conversation in a vendor account. A generic BI suite is a dashboard product. DAPP keeps the brain, the files, and the tables on infrastructure the operator owns, and it exposes that through authenticated HTTP so any AI or caller can use it.

## Shipped vs planned

Shipped today:

- pgvector memories with required CoALA `taxonomy`
- Authenticated HTTP API
- Private lake plus DuckDB
- MotherDuck `/run/*` as an optional warehouse attach; offload brings warehouse results home to the lake

Planned, not live:

- DAPP Face, the human window over the same authenticated API
- MCP
- Artifacts on the lake
- Hierarchical taxonomy (domains, topics, tags) as a separate organizer from CoALA `taxonomy`
- Ontology support

Keep this page honest when those items ship. See the [roadmap](./roadmap.md).

## Next

- [USP](./usp.md) — private brain, lake multiplier, and hosting claims
- [Intro](./intro.md) — product scope
- [Getting started](./getting-started.md) — compose, auth, health
- [Roadmap](./roadmap.md) — shipped vs planned

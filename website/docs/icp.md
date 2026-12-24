---
sidebar_position: 2
title: Who it is for
---

# Who DAPP is for

DAPP is the private brain for any AI. Open source. Runs on your machine.

If you already have a model and you want that model to remember, follow skills, keep a soul, and see your files on hardware you control, DAPP is for you.

## Caller ranking

Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Then other agents and clients attach: Codex, Cursor, ChatGPT, n8n, local agents, and similar HTTP callers.

You attach over authenticated HTTP with `DAPP_API_KEY`. Memories live on dedicated pgvector Postgres. Each memory carries the required CoALA `taxonomy` field: `episodic`, `semantic`, `procedural`, or `sensory`. Skills, soul, state, and the operator ontology live on a lake you own.

MCP is planned. HTTP is the live attach path today.

## Builders with a model they already trust

You run Hermes on your own machine, or you run Claude. You want that AI to keep memories, skills, soul, state, and a shared vocabulary on hardware you control. You refuse vendor memory and vendor file stores.

The brain is what you came for. The private lake multiplies it: files, tables, and skills the brain can see today. Artifacts on that lake are planned NEXT.

Codex, Cursor, ChatGPT, n8n, local agents, and similar callers use the same authenticated HTTP contract. They send `DAPP_API_KEY` and never receive database or lake credentials.

## Small teams on one private box

A team can host the same brain and lake on a laptop, a lab machine, or a privately hosted server. Everyone shares one DAPP instance. Each caller still talks HTTP with the API key. Database, lake, and optional warehouse credentials stay inside DAPP.

Local compose uses SeaweedFS for the lake and DuckDB for query. Point the same stack at R2 or S3 when the team wants an object store they control.

DAPP Face the mascot is shipped. Face v0 Knowledge Explorer is live at `/face`. Remaining Face screens are NOW on the roadmap and are not live. HTTP, Swagger `/docs`, and local tools such as the DuckDB UI stay available.

## Callers already on the HTTP API

n8n and CDB already talk to DAPP. Those products keep their own jobs: n8n orchestrates, CDB runs the CRM surface. DAPP stores memories, ontology, skills, soul, state, lake objects, and optional managed analytics jobs.

That path is live today. MCP is planned.

## A different kind of product

DAPP is for people who want a private brain and a private lake they can host.

Look elsewhere if you want a hosted chat app or a generic BI suite. Hosted chat keeps the conversation in a vendor account. A BI suite is a dashboard product. DAPP keeps the brain, the files, and the tables on infrastructure you own, and it exposes that through authenticated HTTP so any AI or caller can use it.

## Shipped vs planned

Shipped today: pgvector memories with required CoALA `taxonomy`, ontology vocabulary and grounding, authenticated HTTP API, Face Knowledge Explorer, private lake plus DuckDB, and managed analytics `/run/*` as an optional warehouse attach.

NOW: remaining DAPP Face screens. NEXT: DIKW Private Brain and lake artifacts. LATER: MCP and hierarchical taxonomy. See the [roadmap](./roadmap.md).

## Next

- [Why DAPP](./usp.md)
- [Getting started](./getting-started.md)
- [The story](./intro.md)

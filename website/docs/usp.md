---
sidebar_position: 3
title: Why DAPP
---

# Why DAPP

DAPP is the private brain for any AI. Open source. Runs on your machine.

This page is the public copy of the repo USP. The source of truth is [`docs/USP.md`](https://github.com/Data-Biz-AI-Consultancy/DAPP/blob/main/docs/USP.md).

You keep the model you already use. DAPP gives that model memory, files, and a place to work, on hardware you control.

## A private brain any AI can attach to

The killer feature is a private brain.

That brain holds memories any AI can recall, skills as file-based procedures, a soul document, and durable working state. Local embeddings power memory search and skill discovery.

Claude, Cursor, a local agent, n8n, or CDB all talk the same authenticated HTTP contract. MCP is planned. Memory stays HTTP-only today. See [private brain](./features/memories.md) and [AI first](./features/ai-first.md).

## The lake multiplies the brain

A brain that only stores sentences can recall. A brain that can open your lake can work on your actual stuff.

Files, tables, and skills sit on storage you own. The brain sees them through DAPP. Query with DuckDB. Land sensitive files under `raw/`. Keep warehouse tables under `warehouse/`. Skills live on the lake beside the rest of the brain.

Artifacts on the lake are planned, DAPP’s take on [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts). See [private lake](./features/private-lake.md).

## Runs on a machine you control

Laptop, lab box, or privately hosted server. Local Docker Compose brings up the API, pgvector memories, and the private lake. Production operators pull a pinned image and inject secrets at deploy time.

PII and sensitive tabular data stay on the lake. Memories stay on dedicated pgvector Postgres. Skills, soul, state, and backups stay on the Hermes lake plane.

## Open source, credentials stay inside

DAPP is MIT licensed and privately hostable. Callers send `DAPP_API_KEY`. They never receive Postgres, lake, or MotherDuck credentials.

Health probes stay public. Every product route requires the API key.

## MotherDuck when a warehouse job needs it

Private default analytics is lake plus DuckDB. Attach MotherDuck for managed warehouse scale or CRM sync. Ingest, transform, and offload run through authenticated `/run/*`. Offload brings warehouse results home to the lake so the brain can see them.

A deeper warehouse control plane remains planned. See [MotherDuck](./features/motherduck.md).

## Face is the planned human window

DAPP Face the mascot is shipped. DAPP Face the product UI is planned: a simple human window over the same authenticated API. Until Face ships, people use HTTP, Swagger `/docs`, and local tools. See [design](./design.md) and the [roadmap](./roadmap.md).

## Next

- [Who it is for](./icp.md)
- [Getting started](./getting-started.md)
- [The story](./intro.md)

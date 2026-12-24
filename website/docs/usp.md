---
sidebar_position: 3
title: Why DAPP
---

# Why DAPP

DAPP is the private brain for any AI. Open source. Runs on your machine.

You keep the model you already use. DAPP gives that model memory, files, and a place to work, on hardware you control.

## A private brain any AI can attach to

The killer feature is a private brain.

That brain holds memories any AI can recall, skills as file-based procedures, a soul document, durable working state, and an operator ontology that names what those memories and lake tables mean. Local embeddings power memory search and skill discovery.

Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Then Codex, Cursor, ChatGPT, n8n, local agents, CDB, and similar callers talk the same authenticated HTTP contract with `DAPP_API_KEY`. MCP is planned. Memory stays HTTP-only today. DIKW Private Brain is planned NEXT: memories start as Data, then curation or distillation writes derived Information, Knowledge, and Wisdom. See [private brain](./features/private-brain.md) and [AI first](./features/ai-first.md).

## The lake multiplies the brain

A brain that only stores sentences can recall. A brain that can open your lake can work on your actual stuff.

Files, tables, and skills sit on storage you own. The brain sees them through DAPP. Query with DuckDB. Land sensitive files under `raw/`. Keep warehouse tables under `warehouse/`. Skills live on the lake beside the rest of the brain.

Artifacts on the lake are planned NEXT, DAPP’s take on [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts). See [private lake](./features/private-lake.md).

## Private analytics

Private analytics runs on your machine with the lake and DuckDB. Day-to-day queries stay on hardware you control. See [private analytics](./features/private-analytics.md).

## Runs on a machine you control

Laptop, lab box, or privately hosted server. Local Docker Compose brings up the API, pgvector memories, and the private lake. Production operators pull a pinned image and inject secrets at deploy time.

PII and sensitive tabular data stay on the lake. Memories stay on dedicated pgvector Postgres. Skills, soul, state, ontology, and backups stay on the Hermes lake plane.

## Open source, credentials stay inside

DAPP is MIT licensed and privately hostable. Callers send `DAPP_API_KEY`. They never receive Postgres, lake, or warehouse credentials.

Health probes stay public. Every product route requires the API key.

## Managed analytics when a warehouse job needs scale

Private default analytics is lake plus DuckDB. Attach managed analytics for warehouse scale or CRM sync. Ingest, transform, and offload run through authenticated `/run/*`. Offload brings warehouse results home to the lake so the brain can see them.

A deeper warehouse control plane remains planned. See [managed analytics](./features/managed-analytics.md).

## Face is the human window

DAPP Face the mascot is shipped. Face v0 Knowledge Explorer is live at `/face`. Remaining Face screens are NOW on the roadmap and are not live. See [DAPP Face](./features/dapp-face.md), [design](./design.md), and the [roadmap](./roadmap.md).

## Next

- [Who it is for](./icp.md)
- [Getting started](./getting-started.md)
- [The story](./intro.md)

---
sidebar_position: 7
title: Roadmap
---

# Roadmap

DAPP is the private brain for any AI. Open source. Runs on your machine.

This page separates what you can run from this repo, what is in active work, and what is still planned. NOW, NEXT, and LATER items are not live.

## Available now

These surfaces are in the current tree. Ontology and Face v0 are not in production pin **v0.1.0** yet. Pull that pin from GHCR with [getting started](./getting-started.md). See the [changelog](./changelog.md).

- Private brain: pgvector memories with required CoALA `taxonomy` (`episodic`, `semantic`, `procedural`, `sensory`), plus skills, soul, state, and ontology
- DAPP Face memory map at `/face`
- Private lake: SeaweedFS, R2, or S3
- Private analytics: lake plus DuckDB day-to-day queries on hardware you control
- Authenticated HTTP attach for memories, ontology, skills, state, soul, backups, lake, and optional MotherDuck managed analytics `/run/*`

See [getting started](./getting-started.md) to run this stack.

## NOW

This is the only item in active implementation. It is not live.

- **DAPP Face (frontend)** — remaining Face screens: ingest, skills, soul, state, lake, and analytics. The memory map at `/face` is already in the current tree. See [DAPP Face](./features/dapp-face.md).

## NEXT

These are the next planned ships. They are not live.

- **DIKW Private Brain** — lake files and tables are Data. Memories are Information. Knowledge is skills, ontology, and the knowledge graph. Wisdom is curated Knowledge. Source rows stay at their original level. CoALA `taxonomy`, `category`, `ontology_concepts`, and planned hierarchical taxonomy stay separate organizers. Soul stays identity; Wisdom is curated Knowledge. Skills, ontology, the lake, and memories ship today. DIKW as the organizer stays NEXT. See [DIKW](./features/dikw.md) under [private brain](./features/private-brain.md).
- **Artifacts** — planned working files on the private lake, DAPP’s take on [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts). See [Artifacts](./features/artifacts.md) under [private lake](./features/private-lake.md). There is no artifacts API yet.

## LATER

These stay planned. They are not live.

- **Hierarchical taxonomy** — domains, topics, and tags for memories and artifacts. This is a separate organizer from the shipped CoALA `taxonomy` field.
- **MCP attach** — currently retired. Memory stays HTTP-only. A future MCP surface would reuse `DAPP_API_KEY`. See [MCP](./mcp.md) under [Integrations](./integrations.md).
- **Analytics recipes** — richer lake processing so the brain can work more of what lands. Available now: private analytics as object I/O plus DuckDB over tabular files. See [private analytics](./features/private-analytics.md).
- **Deeper warehouse control plane** — beyond `/run/ingest`, `/run/transform`, and `/run/offload`. MotherDuck `/run/*` is the optional attach available now. See [Managed analytics](./managed-analytics.md) and [MotherDuck](./motherduck.md) under [Integrations](./integrations.md).

ML routes remain retired and are not on this roadmap unless a product decision reopens them.

See [Who DAPP is for](./icp.md) and [changelog](./changelog.md).

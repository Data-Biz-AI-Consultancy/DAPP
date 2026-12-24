---
sidebar_position: 5
title: Roadmap
---

# Roadmap

DAPP is the private brain for any AI. Open source. Runs on your machine.

What you can use today is shipped. Planned work is labeled NOW, NEXT, or LATER. Planned items are not live.

## Shipped today

- Private brain: pgvector memories with required CoALA `taxonomy` (`episodic`, `semantic`, `procedural`, `sensory`), plus skills, soul, state, and ontology
- DAPP Face Knowledge Explorer at `/face`
- Private lake: SeaweedFS, R2, or S3
- Private analytics: lake plus DuckDB day-to-day queries on hardware you control
- Authenticated HTTP attach for memories, ontology, skills, state, soul, backups, lake, and optional managed analytics `/run/*`
- Ontology: operator RDF/OWL vocabulary, `/ontology` resolve and mappings, optional memory concept tags
- GHCR image publish; operators deploy a pinned tag

See [getting started](./getting-started.md) to run the shipped stack.

## NOW

No planned item is in active implementation. The current product is the shipped brain, lake, and HTTP attach.

## NEXT

These are the next planned ships. They are not live.

- **Artifacts** — planned working files on the private lake, DAPP’s take on [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts). There is no artifacts API yet.

## LATER

These stay planned. They are not live.

- **Hierarchical taxonomy** — domains, topics, and tags for memories and artifacts. This is a separate organizer from the shipped CoALA `taxonomy` field.
- **MCP attach** — currently retired. Memory stays HTTP-only. A future MCP surface would reuse `DAPP_API_KEY`.
- **Remaining DAPP Face screens** — ingest, skills, soul, state, lake, and analytics. Knowledge Explorer is shipped. See [DAPP Face](./features/dapp-face.md).
- **Analytics recipes** — richer lake processing so the brain can work more of what lands. Shipped today: private analytics as object I/O plus DuckDB over tabular files. See [private analytics](./features/private-analytics.md).
- **Deeper DWH control plane** — beyond `/run/ingest`, `/run/transform`, and `/run/offload`. Managed analytics `/run/*` is the shipped optional attach.

ML routes remain retired and are not on this roadmap unless a product decision reopens them.

See [intro](./intro.md), [who it is for](./icp.md), [why DAPP](./usp.md), and [changelog](./changelog.md).

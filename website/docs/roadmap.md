---
sidebar_position: 6
title: Roadmap
---

# Roadmap

Shipped work is the private brain, the private lake, authenticated HTTP attach, and optional MotherDuck `/run/*`. Items below are **planned** unless marked otherwise. Sequence follows the product loop: attach more AIs, deepen what the brain can see, then give a human Face, then artifacts and organizers, then a deeper DWH.

## Shipped today

- Authenticated HTTP API for memories, skills, state, soul, backups, lake, and MotherDuck `/run/*`
- pgvector memories with required CoALA `taxonomy` (`episodic` \| `semantic` \| `procedural` \| `sensory`)
- Private lake (SeaweedFS / R2 / S3) and DuckDB query
- GHCR image publish; operators deploy

## Planned

| Order | Item | Status | Notes |
|-------|------|--------|-------|
| 1 | MCP attach | Planned | Currently retired. HTTP `/memory/*` remains the live memory API. Future MCP would reuse `DAPP_API_KEY`. |
| 2 | Lake demo depth | Planned | Richer processing so the brain can work more of what lands on the lake. Shipped today: object I/O plus DuckDB over tabular files. |
| 3 | DAPP Face UI | Planned | Human window over the same authenticated API. DAPP Face is also the mascot brand today. |
| 4 | Artifacts | Planned | Inspired by [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts); store on the private lake. |
| 5 | Hierarchical taxonomy / ontology | Planned | Domains, topics, and tags for memories and artifacts. Distinct from the current CoALA `taxonomy` field. Ontology later. |
| 6 | Deeper DWH control plane | TBD | Beyond `/run/ingest`, `/run/transform`, and `/run/offload`. |

MCP is **planned** for the product and currently retired in code. ML routes under `src/ml/` remain retired and are not on this roadmap unless a product decision reopens them.

See [intro](./intro.md), [ICP](./icp.md), [USP](./usp.md), and [architecture](./architecture.md).

---
sidebar_position: 6
title: Roadmap
---

# Roadmap

Shipped work is the current HTTP control plane. Items below are **planned** unless marked otherwise.

## Shipped today

- Authenticated HTTP API for memories, skills, state, soul, backups, lake, and MotherDuck `/run/*`
- pgvector memories with required CoALA `taxonomy` (`episodic` \| `semantic` \| `procedural` \| `sensory`)
- Private lake (SeaweedFS / R2 / S3) and DuckDB query
- GHCR image publish; operators deploy

## Planned

| Item | Status | Notes |
|------|--------|--------|
| Hierarchical taxonomy | Planned | Domains, topics, and tags for memories and artifacts. Distinct from the current CoALA `taxonomy` field. |
| Ontology | Planned | Ontology support on memories / knowledge planes. |
| MCP | Planned | Currently retired. HTTP `/memory/*` remains the live memory API. |
| Artifacts | Planned | Inspired by [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts); store on the private lake. |
| DAPP Face UI | Planned | Product UI. DAPP Face is also the mascot brand today. |
| Deeper DWH control plane | TBD | Beyond `/run/ingest`, `/run/transform`, and `/run/offload`. |

MCP is **planned** for the product and currently retired in code. ML routes under `src/ml/` remain retired and are not on this roadmap unless a product decision reopens them.

See [intro](./intro.md) and [architecture](./architecture.md).

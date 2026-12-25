---
title: Artifacts
sidebar_label: Artifacts
---

# Artifacts

Artifact storage is planned on the [private lake](./private-lake.md). Agents publish working files there. People and any attached AI can keep, open, and extend those files on hardware you control.

This is DAPP’s take on [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts): an agent-agnostic home for generated artifacts, stored on the lake the brain can already see.

This work is **NEXT** on the [roadmap](../roadmap.md). It is not live. There is no artifacts API yet.

## What this page covers

Today the lake already holds files, tables, skills, soul, state, and ontology. Artifact storage is the next working-file plane on that same lake: HTML pages, markdown, and later other generated files the brain should keep after a session ends.

Shipped lake puts still land under `raw/` through [private lake](./private-lake.md). Those landing objects stay the current file path. Artifact storage is a later, dedicated store for generated working files.

Memories stay on pgvector. Skills stay on `hermes/{instance}/skills/`. Artifacts are a separate lake citizen.

## Planned behavior

- Any attached AI publishes an artifact over authenticated HTTP with `DAPP_API_KEY`. Hermes is first-class for open-source and self-hosted users. Claude is also first-class.
- Artifact bytes live on the private lake. Callers never receive lake credentials.
- People preview and keep those files through DAPP Face after the Face screens for this work land. Remaining Face screens are NOW. Artifact storage itself is NEXT.
- Hierarchical taxonomy (domains, topics, tags) is planned LATER and would organize memories and artifacts. That organizer is separate from shipped CoALA `taxonomy`.

There is no artifacts HTTP surface yet. Do not treat `/lake/objects` as the artifacts API.

## Related

- [Private lake](./private-lake.md)
- [Private analytics](./private-analytics.md)
- [Private brain](./private-brain.md)
- [DAPP Face](./dapp-face.md)
- [Roadmap](../roadmap.md)

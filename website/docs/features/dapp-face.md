---
title: DAPP Face
sidebar_label: DAPP Face
---

# DAPP Face

DAPP Face is the human window over the same authenticated API.

The mascot is live. Face v0 **Knowledge Explorer** is live at `/face`. Remaining Face screens are planned.

HTTP remains the caller attach path. Hermes and Claude are first-class. Codex, Cursor, ChatGPT, n8n, local agents, and similar callers send `DAPP_API_KEY`. See [AI first](./ai-first.md).

## Knowledge Explorer

Open `http://localhost:8000/face` after the API is up. Paste `DAPP_API_KEY`. The explorer maps pgvector memories:

- Domains come from embedding clusters
- Types come from the first `ontology_concepts` tag, else `category`, else `Untagged`
- Each memory is an entity, with cosine neighbors and shared-concept connections

CoALA `taxonomy` is a filter chip. Hierarchical taxonomy stays planned.

If the map is empty, ingest memories first. See [getting started](../getting-started.md).

Static Face files need no API key. Map data calls still send `X-API-Key`. The key stays in the browser session; it is not baked into the UI build.

## Still planned

Ingest forms, skills, soul, state, lake, and analytics screens are not in Face v0. Until those land, use HTTP, Swagger `/docs`, and local tools such as the DuckDB UI.

## Related

- [Design](../design.md)
- [Roadmap](../roadmap.md)
- [Private brain](./private-brain.md)
- [Private lake](./private-lake.md)
- [AI first](./ai-first.md)

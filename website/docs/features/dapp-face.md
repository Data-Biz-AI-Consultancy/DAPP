---
title: DAPP Face
sidebar_label: DAPP Face
---

# DAPP Face

DAPP Face is the human window over the same authenticated API.

It is the place a person opens the private brain, the lake, and analytics on hardware they control. Face will cover memories, ingest, skills, soul, state, lake files, and analytics in one UI.

The mascot is live. Brand drawings and gallery rules live on [Design](../design.md). Face v0 Knowledge Explorer is live at `/face`. Remaining Face screens are NOW on the roadmap and are not live.

HTTP remains the caller attach path. Hermes and Claude are first-class. Codex, Cursor, ChatGPT, n8n, local agents, and similar callers send `DAPP_API_KEY`. See [Authentication](../authentication.md).

## What Face is for

A person should be able to see what the brain stored and what the lake holds without hopping across operator consoles.

| Screen | Role | Status |
|--------|------|--------|
| Memories | Map and inspect pgvector memories | Shipped at `/face` |
| Ingest | Teach the brain from the UI | NOW |
| Skills | Browse and manage skill packages | NOW |
| Soul | Read and edit identity | NOW |
| State | Inspect working state | NOW |
| Lake | Browse files and objects the brain can see | NOW |
| Analytics | Query lake tables on the machine | NOW |

Open `http://localhost:8000/face` after the API is up. Paste `DAPP_API_KEY`.

## Memories

Face v0 maps pgvector memories:

- Domains come from embedding clusters
- Types come from the first `ontology_concepts` tag, else `category`, else `Untagged`
- Each memory is an entity, with cosine neighbors and shared-concept connections

CoALA `taxonomy` is a filter chip. Hierarchical taxonomy stays planned LATER. DIKW layers stay planned NEXT.

If the map is empty, attach an AI and ingest memories. See [getting started](../getting-started.md).

Static Face files need no API key. `GET /face` serves the memory map shell with no key. Map data calls still send `X-API-Key`. The key stays in the browser session; it is not baked into the UI build.

## NOW

Ingest, skills, soul, state, lake, and analytics screens are the current Face work. They complete Face as the one human window. They are not in Face v0.

Until those screens land, HTTP and Swagger `/docs` stay available. Local compose also still exposes operator lake views for files and tables. Those operator views are temporary stand-ins. Face lake and analytics screens replace them.

DIKW layers on Face wait for the NEXT DIKW Private Brain ship. The memory map stays the shipped Face v0 screen.

## Related

- [Design](../design.md)
- [Roadmap](../roadmap.md)
- [Private brain](./private-brain.md)
- [Private lake](./private-lake.md)
- [Private analytics](./private-analytics.md)
- [Getting started](../getting-started.md)

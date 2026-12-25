---
sidebar_position: 8
title: Changelog
---

# Changelog

DAPP is the private brain for any AI. Open source. Runs on your machine.

This page is the public, product-facing history. Product numbering starts at **0.1.0**. The release log that semantic-release updates lives at repo-root [`CHANGELOG.md`](https://github.com/Data-Biz-AI-Consultancy/DAPP/blob/main/CHANGELOG.md).

## Unreleased

Public docs now follow one reader path.

- [Who DAPP is for](./icp.md) merges Intro, Who it is for, and Why DAPP. It covers the story, Principles, the people DAPP helps, and the Why DAPP claims in business language. Old `/docs/intro` and `/docs/usp` URLs redirect there. [Getting started](./getting-started.md) stays the next step.
- Who DAPP is for groups Principles as Ownership (Private by default, Sovereign, Open source / portability), Any AI (AI first, AI / tooling agnostic), and Human window. Face v0 Knowledge Explorer is live at `/face` in newer builds. Remaining Face screens are NOW.
- Who DAPP is for names people who use Claude or another proprietary model and want their precious data to stay on a machine they control. It also names teams in healthcare, finance, and banking that keep sensitive memories, files, and tables under their own control, and small teams that share one DAPP instance.
- Ontology v1 is in the current tree: operator RDF/OWL vocabulary on the lake, authenticated `/ontology/*` HTTP, optional memory `ontology_concepts`, search grounding, and explicit lake-table mappings. Face v0 is also in the current tree at `/face`, backed by `/memory/knowledge-map`. This is not in a production tag yet.
- Features nest Ontology and planned DIKW under Private brain, and planned Artifacts under Private lake. Private analytics stays the lake plus DuckDB default. Design sits under DAPP Face.
- Integrations groups Authentication, API, Managed analytics, MotherDuck, and MCP. Managed analytics is the optional warehouse attach when a job needs scale. MotherDuck is the shipped attach. The parent page lives at `/docs/managed-analytics`. Old `/docs/features/managed-analytics` and `/docs/dwh` redirect there. MCP stays planned LATER with the same `DAPP_API_KEY`. A deeper warehouse control plane stays planned LATER.
- Attach notes from the former AI first page now live on Getting started and Who it is for. Architecture and Operator notes now live on the feature pages and Getting started. Old `/docs/architecture`, `/docs/operators`, and `/docs/features/ai-first` URLs redirect to the live pages.
- Roadmap and Changelog sit together in the sidebar and footer. The footer follows the same groups: Product, Features, Integrations, Roadmap & changelog, and More.
- Getting started pulls the GHCR image and deploys pin `v0.1.0`. After the stack is up, it points any AI agent at the public OpenAPI docs (`/openapi.json`, `/docs`) and `DAPP_API_KEY` from the environment or a local uncommitted file. Creating a DAPP skill first is optional and recommended.
- Compose uses the default project network. Callers reach DAPP on the published API port.

Roadmap: DAPP Face remaining screens are NOW. DIKW Private Brain and artifacts are NEXT. Planned items are not live.

## 0.1.0

First product release. Deploy pin **v0.1.0** from GHCR. After that, versions stay on the `0.x` line.

Shipped in this line:

- Private brain: pgvector memories with required CoALA `taxonomy`, plus skills, soul, and durable state
- Authenticated HTTP attach with `DAPP_API_KEY`
- Private lake on SeaweedFS, with skills nested under the Hermes lake plane
- Private analytics: lake plus DuckDB, including the local DuckDB UI sidecar
- Managed analytics ingest for Buffer, Zernio, LinkedIn, Eurostat, and related sources
- GHCR image publish; operators deploy a pinned tag

See [getting started](./getting-started.md) to pull the GHCR image, deploy, and point an AI agent at OpenAPI.

## What is live now

The current product story is the private brain, ontology, the private lake, private analytics, authenticated HTTP attach, and optional MotherDuck managed analytics. Planned work is on the [roadmap](./roadmap.md), labeled NOW, NEXT, or LATER. Planned items are not live.

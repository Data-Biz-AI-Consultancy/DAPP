---
sidebar_position: 6
title: Changelog
---

# Changelog

DAPP is the private brain for any AI. Open source. Runs on your machine.

This page is the public, product-facing history. The release log that semantic-release updates lives at repo-root [`CHANGELOG.md`](https://github.com/Data-Biz-AI-Consultancy/DAPP/blob/main/CHANGELOG.md). This page summarizes that file. It does not invent releases.

## Unreleased

Ontology v1 is in the current tree: operator RDF/OWL vocabulary on the lake, authenticated `/ontology/*` HTTP, optional memory `ontology_concepts`, search grounding, and explicit lake-table mappings. Face v0 Knowledge Explorer is also in the current tree at `/face`, backed by `/memory/knowledge-map`. This is not in a production tag yet.

Roadmap: DAPP Face remaining screens are NOW. DIKW Private Brain and artifacts are NEXT. Planned items are not live.

## Version 0.1.0

DAPP numbering is reset to **0.1.0** because the product is still pre-1.0.

The next production Release publishes **v0.1.0**. After that, versions stay on the `0.x` line. `v1.x` tags (`v1.0.0` through `v1.4.0`) were retired. Those older notes remain below as a record of what shipped under the previous tags.

Until `v0.1.0` is published, leftover images from the retired 1.x line may still be pullable. Operators should deploy the pinned 0.x tag once that Release exists. See [operators](./operators.md).

## Recent shipped changes

These notes come from the retired 1.x tags. They describe work that already shipped.

### 1.4.0 — 23 Dec 2026

- Local DuckDB UI sidecar for the private lake.

### 1.3.0 — 13 Dec 2026

- Private lake moved to SeaweedFS. Skills nest under the Hermes lake plane.

### 1.2.0 through 1.2.8 — 12–13 Dec 2026

- Skills search, durable state KV, and self-hosted deploy notes.
- Follow-up fixes so memories Postgres bootstrap and release migrate stay reliable.

### 1.1.0 and 1.1.1 — 1 Nov 2026

- Buffer and Zernio ingest.
- Stronger LinkedIn and Eurostat ingest.
- Production API keys for those ingest sources.

### 1.0.0 — 29 Oct 2026

- First semantic production release.

## What is live now

The current product story is the private brain, ontology, the private lake, private analytics, authenticated HTTP attach, and optional managed analytics. Planned work is on the [roadmap](./roadmap.md), labeled NOW, NEXT, or LATER. Planned items are not live.

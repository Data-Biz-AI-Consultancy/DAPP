# Ideal customer profile

DAPP is the private brain for any AI. Open source. Runs on your machine.

This file is the repo source of truth for who DAPP is for. The public docs copy is [`website/docs/icp.md`](../website/docs/icp.md). Positioning claims live in [`USP.md`](USP.md).

## Caller ranking

Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Then other agents and clients attach: Codex, Cursor, ChatGPT, n8n, local agents, and similar HTTP callers.

They already have a model. They want that model to remember, follow skills, keep a soul, keep durable state, and share a vocabulary on a machine they control. Attachment today is authenticated HTTP with `DAPP_API_KEY`. Memories live on dedicated pgvector Postgres with the required CoALA `taxonomy` field (`episodic`, `semantic`, `procedural`, `sensory`). Skills, soul, state, and the operator ontology live on a private lake they own.

The brain is the product they came for. The lake is the multiplier: files, tables, and skills the brain can see today. Artifacts on that lake are planned NEXT.

MCP is planned. Current code has no `/mcp` route.

## Primary

Open-source and self-hosted builders who run Hermes, and builders who run Claude.

Hermes is the first-class citizen for people who host DAPP themselves. Hermes keeps memories, skills, soul, state, and ontology on infrastructure the operator owns. DAPP is that private brain and lake. Hermes talks HTTP with `DAPP_API_KEY`.

Claude is also first-class. A builder running Claude wants the same private brain: memory, skills, soul, state, ontology, and files on a machine they control. Claude attaches over the same authenticated HTTP API.

## Then other agents and clients

Codex, Cursor, ChatGPT, n8n, local agents, and similar callers use the same HTTP contract. They send `DAPP_API_KEY` and never receive database or lake credentials.

## Secondary

A small team hosting that brain and lake on one private box.

They share one DAPP instance: the same memories, skills, soul, state, ontology, and lake. Each caller still talks HTTP with `DAPP_API_KEY`. Database, lake, and optional warehouse credentials stay inside DAPP. The box can be a laptop, a lab machine, or a privately hosted server. Local compose uses SeaweedFS for the lake and DuckDB for query. The same stack points at R2 or S3 when the team wants an object store they control.

DAPP Face the mascot is shipped. Face v0 Knowledge Explorer is live at `/face` for browsing pgvector memories. Remaining Face screens are NOW on the roadmap and are not live. HTTP, Swagger `/docs`, and local tools such as the DuckDB UI stay available.

## Existing wedge

n8n and CDB callers already talk to DAPP on the authenticated HTTP API.

Those callers stay in their own products. n8n keeps orchestration. CDB keeps the CRM surface. DAPP stores memories, ontology, skills, soul, state, lake objects, and optional MotherDuck jobs, and it answers with `X-API-Key` or `Authorization: Bearer`. Callers never receive `DATABASE_URL`, `LAKE_S3_*`, or MotherDuck tokens.

That wedge is live today: authenticated HTTP, pgvector memories, ontology, private lake plus DuckDB, and MotherDuck `/run/*` as an optional warehouse attach. MCP remains planned. Current code has no `/mcp` route.

## Who DAPP is not for

DAPP is for people who want a private brain and a private lake they can host.

DAPP is not for:

- People shopping for a hosted chat app.
- People shopping for a generic BI suite.

Hosted chat products keep the conversation in a vendor account. A generic BI suite is a dashboard product. DAPP keeps the brain, the files, and the tables on infrastructure the operator owns, and it exposes that through authenticated HTTP so any AI or caller can use it.

## Shipped vs planned

Shipped today:

- pgvector memories with required CoALA `taxonomy`
- Authenticated HTTP API
- Private lake plus DuckDB
- MotherDuck `/run/*` as an optional warehouse attach; offload brings warehouse results home to the lake
- Ontology: operator RDF vocabulary, `/ontology` resolve and mappings, optional memory `ontology_concepts`
- DAPP Face Knowledge Explorer at `/face`

NOW, not live:

- Remaining DAPP Face screens beyond Knowledge Explorer

NEXT, not live:

- DIKW Private Brain: memories start as Data; curation or distillation writes derived Information, Knowledge, and Wisdom; the knowledge graph shows Knowledge
- Artifacts on the lake

LATER, not live:

- MCP
- Hierarchical taxonomy (domains, topics, tags) as a separate organizer from CoALA `taxonomy`

Keep this page honest when those items ship.

## Related

- Positioning claims: [`USP.md`](USP.md)
- Product overview: [`README.md`](../README.md)
- Brand system: [`DESIGN.md`](DESIGN.md)
- Public docs copy: [`website/docs/icp.md`](../website/docs/icp.md)

# Unique selling points

DAPP is the private brain for any AI. Open source. Runs on your machine.

You keep the model you already use, including Claude or another proprietary model. DAPP gives that model memory, files, and a place to work, on hardware you control, so your precious data stays with you.

This file is the repo source of truth for DAPP’s claims. The public docs copy is [`website/docs/icp.md`](../website/docs/icp.md), titled Who DAPP is for. Audience fit lives in [`ICP.md`](ICP.md).

## Private brain

The killer feature is a private brain for any AI.

That brain holds:

- **Memories** on dedicated pgvector Postgres (`/memory` ingest, search, and export), with a required CoALA `taxonomy` field (`episodic`, `semantic`, `procedural`, `sensory`)
- **Skills** as file-based packages on the lake (`/skills`, default `SKILLS_BACKEND=s3`)
- **Soul** on the lake (`/config/soul`)
- **State** as durable KV on the lake (`/state`)
- **Ontology** as operator RDF/OWL vocabulary on the lake (`/ontology` resolve, mappings, optional memory tags)
- **Local embeddings** loaded by DAPP for memory search and skill discovery

**Planned NEXT:** DIKW Private Brain. Lake files and tables are Data. Memories are Information. Knowledge is skills, ontology, and the knowledge graph. Wisdom is curated Knowledge. Source rows stay at their original level. CoALA `taxonomy`, `category`, `ontology_concepts`, and planned hierarchical taxonomy stay separate organizers. Soul stays identity; Wisdom is curated Knowledge. Skills, ontology, the lake, and memories ship today. Public docs put Ontology and DIKW under Private brain.

Any AI or HTTP caller uses that brain through the authenticated API. Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Then Codex, Cursor, ChatGPT, n8n, local agents, CDB, and similar callers talk the same HTTP contract with `DAPP_API_KEY`. MCP is planned; memory stays HTTP-only today.

## Lake multiplier

The lake multiplies the brain. Files, tables, and skills sit on storage the operator owns, and the brain can see them through DAPP.

Shipped today:

- Private lake on SeaweedFS locally, or R2 / S3 via `LAKE_S3_*`
- DuckDB query over that lake (`POST /lake/query`)
- Skills on `hermes/{instance}/skills/`
- Landing under `raw/`, warehouse tables under `warehouse/`

Planned NEXT: artifacts on the lake, DAPP’s take on [LM-Artifacts](https://github.com/Data-Biz-AI-Consultancy/LM-Artifacts), so the brain can also see those working files. Public docs: [Artifacts](../website/docs/features/artifacts.md) under Private lake.

The shipped private default is private analytics: lake plus DuckDB on the machine. Day-to-day queries stay on hardware you control. Attach a warehouse only when the job needs one.

## 100% private, private-machine hosting

DAPP is built to run on a machine you control: a laptop, a lab box, or a privately hosted server. Teams in healthcare, finance, and banking can keep memories, files, and tables on infrastructure they host. The local default lake is SeaweedFS. Operators can also point `LAKE_S3_*` at R2 or S3.

The local stack is Docker Compose: API, dedicated pgvector Postgres, private lake, and optional DuckDB UI. Production operators pull a pinned GHCR image and inject secrets at deploy time. `/readyz` checks the lake and pgvector memories before callers depend on them.

PII and sensitive tabular data land on the lake under `raw/` and promote to `warehouse/`. Memories stay on the dedicated pgvector Postgres. Skills, soul, state, ontology, and backups stay on `hermes/{instance}/`.

## Open source

DAPP is MIT licensed and privately hostable. The product repo publishes GHCR images. Operators deploy a pinned `vX.Y.Z` tag. Public docs: [https://data-biz-ai-consultancy.github.io/DAPP/](https://data-biz-ai-consultancy.github.io/DAPP/).

## Credentials stay inside DAPP

Callers send `DAPP_API_KEY` via `X-API-Key` or `Authorization: Bearer`. They never receive Postgres, lake, or MotherDuck credentials.

DAPP owns `DATABASE_URL`, `LAKE_S3_*`, optional `MOTHERDUCK_TOKEN`, and optional `SOURCE_DATABASE_URL`. Other apps interact only through authenticated HTTP. `/healthz` and `/readyz` stay public. Every product route requires the API key. Public docs: [Authentication](../website/docs/authentication.md) under Integrations.

## MotherDuck as optional attach

Managed analytics is the optional warehouse attach. MotherDuck is the shipped attach. Shipped `/run/*` covers ingest, transform, and offload. Public docs: [Managed analytics](../website/docs/managed-analytics.md) under Integrations. The private default remains lake plus DuckDB.

- `POST /run/ingest` pulls sources into MotherDuck
- `POST /run/transform` runs OLAP transforms
- `POST /run/offload` brings warehouse results home to the lake under `raw/olap-offload/{ts}/`

Day-to-day private work stays on the lake plus DuckDB. When a job needs MotherDuck, results return to the lake the brain can see. A deeper warehouse control plane remains planned.

## Face as the human window

DAPP Face the mascot is shipped. Face v0 is live at `/face`: a map of pgvector memories, from embedding-cluster domains down to individual memories. Face is the human window meant to cover memories, lake files, and analytics in one UI.

Remaining Face screens for ingest, skills, soul, state, lake, and analytics are NOW on the [roadmap](../website/docs/roadmap.md). They are not live. HTTP and Swagger `/docs` stay available.

## Shipped vs planned

Shipped today: pgvector memories with CoALA `taxonomy`, ontology vocabulary and grounding, authenticated HTTP API, Face Knowledge Explorer, private lake plus DuckDB, and MotherDuck `/run/*` as optional attach.

NOW, not live: remaining DAPP Face screens. NEXT, not live: DIKW Private Brain and artifacts. LATER, not live: MCP, hierarchical taxonomy, and a deeper warehouse control plane.

## Related

- Audience fit: [`ICP.md`](ICP.md)
- Product overview: [`README.md`](../README.md)
- Brand system: [`DESIGN.md`](DESIGN.md)
- Public docs copy: [`website/docs/icp.md`](../website/docs/icp.md) (Who DAPP is for)

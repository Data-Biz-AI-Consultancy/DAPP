# Ideal customer profile

DAPP is the private brain for any AI. Open source. Runs on your machine.

This file is the repo source of truth for who DAPP is for. The public docs copy is [`website/docs/icp.md`](../website/docs/icp.md), titled Who DAPP is for. That public page lists the product principles in business language, grouped as Ownership, Any AI, and Human window. Positioning claims live in [`USP.md`](USP.md).

## Who this helps

People and small teams who already have a model. They want that AI to remember what they teach it, follow the way they work, and see the files they actually use, on hardware they control.

This includes people who use Claude or another proprietary model and want their precious data to stay on a machine they control, so it is not locked in those providers. They keep the model they already use. DAPP holds the memories, files, and working knowledge.

This also includes teams in regulated industries such as healthcare and finance or banking. They need the data stored securely and kept under their own control. Placing that data with AWS or another US cloud provider can expose those organizations to geopolitical risk. DAPP is built to run on a machine the operator controls: a laptop, a lab box, or a privately hosted server. Memories, files, and tables stay under operator control. The local default lake is SeaweedFS. Operators can also point `LAKE_S3_*` at R2 or S3. DAPP does not claim HIPAA, SOC 2, banking, or other legal or compliance certification.

Vendor memory and vendor file stores keep that work in someone else's account. DAPP keeps a private brain and a private lake on a machine they host, then lets the AI they already use consult it.

Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Then Codex, Cursor, ChatGPT, n8n, local agents, and similar HTTP callers attach the same way.

The brain is what they came for: memories, skills, soul, durable state, and a shared vocabulary. The private lake multiplies that brain with files, tables, and skills it can see today. Artifacts on that lake are planned NEXT.

## Primary

People running their own AI, and people using Claude or other proprietary models.

Open-source and self-hosted users who run Hermes. They want the AI they already trust to keep memories, skills, soul, state, and a shared vocabulary on infrastructure they own.

People who use Claude, ChatGPT, Cursor, or another proprietary model are also primary when they want their precious data to stay on a machine they control. They keep the model they already use. DAPP holds the memories, files, and working knowledge so that data is not locked in those providers.

Hermes is the first-class citizen for people who host DAPP themselves. Claude is also first-class and attaches over the same authenticated HTTP API.

## Regulated industries

Teams in healthcare, finance, banking, and similar regulated work.

They need sensitive data stored securely and kept under their own control, rather than placing it with AWS or another US cloud provider, which can expose the organization to geopolitical risk. DAPP keeps memories on dedicated pgvector Postgres, and files and tables on a private lake the operator hosts. The operator chooses the machine: a laptop, a lab box, or a privately hosted server. Local compose uses SeaweedFS. The same stack can point `LAKE_S3_*` at R2 or S3 when the team wants an object store they control. Private hosting and operator control are the product claim. DAPP does not certify HIPAA, SOC 2, or banking compliance.

## Then other agents and clients

Codex, Cursor, ChatGPT, n8n, local agents, and similar callers use the same HTTP contract. They send `DAPP_API_KEY` and never receive database or lake credentials.

## Secondary

Small teams sharing one workspace.

A small team shares one DAPP instance: the same memories, skills, soul, state, ontology, and lake, including the files and tables the brain can see. They host that brain and lake on a laptop, a lab machine, or a privately hosted server. Hermes, Claude, Codex, Cursor, ChatGPT, n8n, local agents, and similar callers attach with `DAPP_API_KEY`. The team keeps the data. Callers receive the API key. Database, lake, and warehouse credentials stay inside DAPP. One shared private brain keeps the team's memories and working knowledge on infrastructure they host, so every person's AI can consult the same work.

DAPP Face the mascot is shipped. Face v0 Knowledge Explorer is live at `/face` for browsing memories in newer builds. Remaining Face screens are NOW on the roadmap and are not live. HTTP and Swagger `/docs` stay available while the remaining Face screens land.

## Existing wedge

Teams that already run n8n or CDB.

Those products keep their own jobs. n8n keeps orchestration. CDB keeps the CRM surface. DAPP stores memories, ontology, skills, soul, state, lake objects, and optional managed analytics jobs, and answers with `X-API-Key` or `Authorization: Bearer`. Callers never receive `DATABASE_URL`, `LAKE_S3_*`, or MotherDuck tokens.

That path is live today. MCP is planned. Current code has no `/mcp` route.

## Why DAPP

Positioning claims live in [`USP.md`](USP.md). Public [Who DAPP is for](../website/docs/icp.md) names those unique selling points in business language: a private brain any AI can attach to, a lake that multiplies the brain, private analytics on the machine, hosting on a machine you control, open source with credentials kept inside, optional managed analytics, and DAPP Face as the human window.

## The job DAPP does

DAPP is for people who want a private brain and a private lake they can host, then attach any AI to it.

A hosted chat app keeps the conversation in a vendor account. A generic BI suite is a dashboard product. Those are different jobs. DAPP keeps the brain, the files, and the tables on infrastructure the operator owns, and it exposes that through authenticated HTTP so any AI or caller can use it.

## Operator notes

Attachment today is authenticated HTTP with `DAPP_API_KEY`. Memories live on dedicated pgvector Postgres with the required CoALA `taxonomy` field (`episodic`, `semantic`, `procedural`, `sensory`). Skills, soul, state, and the operator ontology live on a private lake they own. Local compose uses SeaweedFS for the lake and DuckDB for query. The same stack points at R2 or S3 when the team wants an object store they control.

MCP is planned. Current code has no `/mcp` route.

## Product line vs first pin

The product line includes ontology and Face v0 in the current tree. Production pin **v0.1.0** does not include ontology HTTP or `/face` yet. Public [Who DAPP is for](../website/docs/icp.md) states that in business language.

## Shipped vs planned

Shipped today:

- pgvector memories with required CoALA `taxonomy`
- Authenticated HTTP API
- Private lake plus DuckDB
- MotherDuck `/run/*` as the shipped optional managed analytics attach; offload brings warehouse results home to the lake
- Ontology: operator RDF vocabulary, `/ontology` resolve and mappings, optional memory `ontology_concepts`
- DAPP Face Knowledge Explorer at `/face`

NOW, not live:

- Remaining DAPP Face screens beyond Knowledge Explorer

NEXT, not live:

- DIKW Private Brain: lake files and tables are Data; memories are Information; Knowledge is skills, ontology, and the knowledge graph; Wisdom is curated Knowledge
- Artifacts on the lake

LATER, not live:

- MCP
- Hierarchical taxonomy (domains, topics, tags) as a separate organizer from CoALA `taxonomy`

Keep this page honest when those items ship.

## Related

- Positioning claims: [`USP.md`](USP.md)
- Product overview: [`README.md`](../README.md)
- Brand system: [`DESIGN.md`](DESIGN.md)
- Public docs copy: [`website/docs/icp.md`](../website/docs/icp.md) (Who DAPP is for)

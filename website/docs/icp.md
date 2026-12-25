---
sidebar_position: 1
title: Who DAPP is for
---

# Who DAPP is for

DAPP is the private brain for any AI. Open source. Runs on your machine. You already have a model that can reason. DAPP lets that model remember what you teach it and see the files you work with, on hardware you control.

## Principles

Ownership first, then any AI, then how people see the work.

### Ownership

- **Private by default.** The brain and lake run on a machine you control.
- **Sovereign.** You keep authority over the data. AI tools get an API key, and the memories, files, and tables stay under your control, including for regulated teams that cannot leave that data with a vendor or US cloud.
- **Open source / portability.** DAPP is open source and privately hostable from a GHCR image, so the brain and lake move with the operator.

### Any AI

- **AI first.** DAPP is built headless first for AI agents and HTTP callers. [Getting started](./getting-started.md) points any AI at OpenAPI.
- **AI / tooling agnostic.** Hermes, Claude, Codex, Cursor, ChatGPT, n8n, local agents, and other HTTP callers attach the same way.

### Human window

- **Human window.** DAPP Face is the human window over the same API. Face v0 Knowledge Explorer is live at `/face`. Remaining Face screens are NOW.

## Who this helps

- **People running their own AI.** You host Hermes and want that assistant to keep memories, skills, and a shared vocabulary with you. Hermes is first-class for open-source and self-hosted users.
- **People using Claude or other proprietary models.** Keep Claude, ChatGPT, Cursor, or another proprietary model, and keep your precious data on a machine you control so it is not locked in those providers. Claude is also first-class.
- **Teams in healthcare, finance, and banking.** Keep sensitive memories, files, and tables under your own control on a laptop, lab machine, or privately hosted server, rather than placing that data with AWS or another US cloud provider and taking on geopolitical risk.
- **Small teams sharing one workspace.** One DAPP instance can hold the same memories, skills, soul, working state, files, and tables for the whole team, on a machine the team hosts.
- **Teams that already run n8n or CDB.** Those products keep their jobs. DAPP holds the private brain, files, and optional warehouse results those tools can call.

## Why DAPP

- **A private brain any AI can attach to.** Memories, skills, soul, working state, and a shared vocabulary sit on your machine, and Hermes, Claude, Codex, Cursor, ChatGPT, n8n, and similar tools attach with one API key.
- **The lake multiplies the brain.** Files, tables, and skills live on storage you own, so the brain can work on your actual stuff.
- **Private analytics on the machine.** Day-to-day queries run on the lake plus DuckDB, on hardware you control.
- **Runs on a machine you control.** Laptop, lab machine, or privately hosted server; memories, files, and tables stay on infrastructure you host.
- **Open source, credentials stay inside.** DAPP is open source, and callers send only the API key; database, lake, and warehouse passwords stay inside DAPP.
- **Optional managed analytics when a warehouse job needs scale.** Private default analytics stays on the lake; attach a warehouse when the job needs one, then bring results home.
- **DAPP Face is the human window.** Face starts with a map of memories over the same authenticated API.

## What is ready today

The current product line includes memories, skills, soul, state, a private lake, private analytics, and authenticated attach. Ontology and Face v0 Knowledge Explorer are in newer builds. Pin **v0.1.0** includes the private brain, lake, analytics, and attach; it does not yet include ontology or Face v0 Knowledge Explorer.

NOW, not live: remaining DAPP Face screens. NEXT, not live: DIKW Private Brain and artifacts on the lake. LATER, not live: MCP attach, hierarchical taxonomy, and a deeper warehouse control plane. See the [roadmap](./roadmap.md).

## Start

[Getting started](./getting-started.md) is the short path: pull the GHCR image, deploy, then point any AI agent at the OpenAPI docs and start working.

---
sidebar_position: 1
title: Intro
---

# DAPP (Data App)

DAPP is the private brain for any AI. Open source. Runs on your machine.

## The problem

You already have a model. Hermes, Claude, or another agent can reason. What it cannot do, on hardware you control, is remember what you taught it and see the files you actually work with.

Vendor memory and vendor file stores keep that brain in someone else's account. A hosted chat app keeps the conversation. A BI suite keeps the dashboard. Neither one is a private brain.

## The promise

Give any AI a private brain. Teach a fact once. Drop a file on a lake you own. Attach the model you already use. The brain remembers. The lake multiplies what that brain can see: files, tables, skills, and later artifacts.

DAPP Face Knowledge Explorer is the human window over pgvector memories. Managed analytics is an optional warehouse attach when you need scale. Day-to-day work stays on the lake plus DuckDB. DIKW Private Brain is planned NEXT: memories start as Data until curation or distillation writes Information, Knowledge, and Wisdom.

## Who it is for

Open-source and self-hosted builders running Hermes, and builders running Claude, who want that AI to remember, and to see files, on a machine they control. Codex, Cursor, ChatGPT, n8n, local agents, and similar callers attach the same way. A small team can host the same brain and lake on one private box.

See [who DAPP is for](./icp.md) and [why DAPP](./usp.md).

## What you get

Shipped today:

- A private brain: memories any AI can recall, plus skills, soul, state, a shared ontology, and Face Knowledge Explorer
- A private lake: files and tables the brain can query
- Private analytics: lake plus DuckDB on the machine; day-to-day queries stay on hardware you control
- Authenticated HTTP attach: callers send `DAPP_API_KEY` and never receive database or lake credentials
- Optional managed analytics: warehouse jobs when you want managed scale; offload brings results home to the lake

Planned, labeled as such:

- NOW: remaining DAPP Face screens
- NEXT: DIKW Private Brain
- NEXT: artifacts on the lake
- LATER: MCP attach
- LATER: hierarchical taxonomy
- LATER: a deeper warehouse control plane

The mascot is live. Knowledge Explorer is live at `/face`. Remaining Face screens are NOW and are not live. See the [roadmap](./roadmap.md), the [changelog](./changelog.md), and the [design gallery](./design.md).

## The 60-second loop

1. Compose up. The private brain and lake start on your machine.
2. Attach an AI with `DAPP_API_KEY`. HTTP is live today.
3. Teach a memory and query a private file. The brain recalls what you stored and reads what lives on the lake.

## Start

[Getting started](./getting-started.md) is the short path: Docker Compose, then one authenticated memory or lake call.

When you want the machinery later: [private brain](./features/private-brain.md), [ontology](./features/ontology.md), [private lake](./features/private-lake.md), [private analytics](./features/private-analytics.md), [DAPP Face](./features/dapp-face.md), [managed analytics](./features/managed-analytics.md), [attach any AI](./features/ai-first.md), [API overview](./api.md), [operators](./operators.md).

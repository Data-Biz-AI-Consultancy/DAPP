---
title: Integrations
sidebar_label: Integrations
---

# Integrations

Callers attach to DAPP over authenticated HTTP today. MCP is planned LATER.

Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Codex, Cursor, ChatGPT, n8n, local agents, and similar callers use the same contract: base URL plus `DAPP_API_KEY`.

After the stack is up, point any AI agent at `http://localhost:8000/openapi.json` and give it `DAPP_API_KEY` from the environment or a local uncommitted file. Optionally, the agent creates a DAPP skill first. See [getting started](./getting-started.md).

| Page | Role | Status |
|------|------|--------|
| [Authentication](./authentication.md) | `DAPP_API_KEY` for HTTP now, and for MCP later | HTTP shipped |
| [API](./api.md) | Shipped HTTP surface | Shipped |
| [Managed analytics](./managed-analytics.md) | Optional warehouse attach when a job needs scale | Optional |
| [MotherDuck](./motherduck.md) | Shipped optional warehouse attach | Shipped |
| [MCP](./mcp.md) | Future MCP attach | LATER, not live |

DAPP Face is the human window over the same API. See [DAPP Face](./features/dapp-face.md). Day-to-day queries stay on [private analytics](./features/private-analytics.md).

## Related

- [Authentication](./authentication.md)
- [API](./api.md)
- [Managed analytics](./managed-analytics.md)
- [MotherDuck](./motherduck.md)
- [MCP](./mcp.md)
- [Getting started](./getting-started.md)
- [Who DAPP is for](./icp.md)
- [Roadmap](./roadmap.md)

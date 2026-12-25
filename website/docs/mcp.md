---
title: MCP
sidebar_label: MCP
---

# MCP

MCP attach is planned **LATER**. It is not live.

There is no `/mcp` route today. Memory and the rest of DAPP stay on the authenticated [HTTP API](./api.md).

When MCP ships, it reuses `DAPP_API_KEY`. See [Authentication](./authentication.md). Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Other callers will use that same key.

Until then:

- Agents and orchestrators read `/openapi.json`, then attach over HTTP with `X-API-Key` or `Authorization: Bearer`
- Give the agent `DAPP_API_KEY` from the environment or a local uncommitted file
- DAPP Face is the human window over that same API
- Configure callers against the HTTP API. MCP attach waits until it ships

See the [roadmap](./roadmap.md).

## Related

- [Integrations](./integrations.md)
- [Authentication](./authentication.md)
- [API](./api.md)
- [Roadmap](./roadmap.md)

---
title: Managed analytics
sidebar_label: Managed analytics
---

# Managed analytics

Managed analytics is the optional warehouse attach. Use it when a warehouse job needs scale. Day-to-day private work stays on [private analytics](./features/private-analytics.md): lake plus DuckDB on hardware you control.

The private default remains the lake. A warehouse attach is optional. After the job, results come home to the lake so the brain can see them. Callers send `DAPP_API_KEY`. Warehouse credentials stay inside DAPP.

| Page | Role | Status |
|------|------|--------|
| [MotherDuck](./motherduck.md) | Shipped optional warehouse attach | Shipped |

MotherDuck is the shipped attach today. Ingest, transform, and offload run through authenticated `/run/ingest`, `/run/transform`, and `/run/offload`. Offload brings warehouse results home to the lake.

A deeper warehouse control plane is planned **LATER**. It is not live. See the [roadmap](./roadmap.md).

## Related

- [Integrations](./integrations.md)
- [MotherDuck](./motherduck.md)
- [Private analytics](./features/private-analytics.md)
- [Private lake](./features/private-lake.md)
- [API](./api.md)
- [Roadmap](./roadmap.md)

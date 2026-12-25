---
title: Private analytics
---

# Private analytics

Private analytics runs on your machine with the lake and DuckDB. Day-to-day queries stay on hardware you control.

The private lake holds the files and tables. DuckDB is the query engine on that lake. Callers send `DAPP_API_KEY`. Lake credentials stay inside DAPP.

When a warehouse job needs scale, attach optional [managed analytics](../managed-analytics.md). The shipped attach is [MotherDuck](../motherduck.md) under [Integrations](../integrations.md). Offload brings those results home so the brain can query them here.

## Routing

Private-machine default for files already on the lake is DuckDB (`POST /lake/query`). Day-to-day queries stay on hardware you control.

## What you can do today

Run read-only DuckDB SQL over lake objects with `POST /lake/query`. [DAPP Face](./dapp-face.md) is the human window; the Face analytics screen is NOW. Until that screen lands, local compose still offers an operator table view at `http://localhost:4213`.

Shipped query path:

| Method | Path | Role |
|--------|------|------|
| `POST` | `/lake/query` | Read-only DuckDB SQL (`SELECT`/`WITH`) |

`POST /lake/query` body: `sql`, optional `max_rows` (default 500, max 5000).

Shipped processing is lake object I/O plus DuckDB over tabular files such as CSV, TSV, Parquet, JSON, and JSONL. Iceberg tables under `warehouse/` query when the DuckDB Iceberg extension is available. Landing files sit under `raw/`.

The local operator table view can preview those tabular files. The HTTP query contract stays `POST /lake/query`. Face analytics will sit on that same contract.

## Planned

Richer lake processing so the brain can work more of what lands is planned. Shipped today: object I/O plus DuckDB over tabular files. Those planned recipes are not live. See the [roadmap](../roadmap.md).

## Related

- [Private lake](./private-lake.md)
- [Private brain](./private-brain.md)
- [DAPP Face](./dapp-face.md)
- [Managed analytics](../managed-analytics.md)
- [MotherDuck](../motherduck.md)
- [Roadmap](../roadmap.md)

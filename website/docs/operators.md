---
sidebar_position: 7
title: Operator notes
---

# Operator notes

This repository **publishes** images to GHCR. It does **not** deploy or hold host secrets. Operators pull a pinned tag and run production compose.

Image: `ghcr.io/data-biz-ai-consultancy/dapp`

Pin: `ghcr.io/data-biz-ai-consultancy/dapp:${DAPP_IMAGE_TAG}`

## Tags

| Tag | When |
|-----|------|
| `staging`, `sha-<short>`, `sha-<full>` | After CI passes on push to `main` |
| `production`, `latest`, `vX.Y.Z`, `X.Y.Z` | After manual Release workflow |

Merge to `main` publishes floating `:staging`. Production release publishes pin `vX.Y.Z`. Deploy the pin; `:production` is a floating alias only.

## Production compose

```bash
docker network create jager_network || true
export DAPP_IMAGE_TAG=v1.4.0
export DAPP_API_KEY=... MOTHERDUCK_TOKEN=...
export POSTGRES_PASSWORD=... LAKE_S3_ACCESS_KEY=... LAKE_S3_SECRET_KEY=...
docker compose -f docker-compose.production.yml -p dapp pull
docker compose -f docker-compose.production.yml -p dapp up -d
curl -fsS http://localhost:8000/healthz
curl -fsS http://localhost:8000/readyz
```

Required production secret **names**: `DAPP_API_KEY`, `POSTGRES_PASSWORD`, `MOTHERDUCK_TOKEN`, `LAKE_S3_ACCESS_KEY`, `LAKE_S3_SECRET_KEY`. Inject at deploy time. Do not commit values or write them to a host `.env` from this repo.

Production `dapp-db` is internal-only (no host publish). `dapp-duckdb-ui` is local compose only. Both stacks attach to external `jager_network`.

`/readyz` still needs `LAKE_S3_*` and pgvector (`DATABASE_URL`, compose-built from `POSTGRES_PASSWORD`).

## Docs site

Product docs publish to [GitHub Pages](https://data-biz-ai-consultancy.github.io/DAPP/) from this repo. Local preview: `cd website && npm ci && npm start`.

See [getting started](./getting-started.md) for the local stack.

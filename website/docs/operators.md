---
sidebar_position: 22
title: Operator notes
---

# Operator notes

This repository **publishes** images to GHCR. It does **not** deploy or hold host secrets. Operators pull a pinned tag and run production compose.

The private-machine core is lake + pgvector. `MOTHERDUCK_TOKEN` is optional for that core and for `/readyz`. It is still required if you run `/run/ingest`, `/run/transform`, or `/run/offload`.

Image: `ghcr.io/data-biz-ai-consultancy/dapp`

Pin: `ghcr.io/data-biz-ai-consultancy/dapp:${DAPP_IMAGE_TAG}`

## Tags

| Tag | When |
|-----|------|
| `staging`, `sha-<short>`, `sha-<full>` | After CI passes on push to `main` |
| `production`, `latest`, `vX.Y.Z`, `X.Y.Z` | After manual Release workflow |

Merge to `main` publishes floating `:staging`. Production release publishes pin `vX.Y.Z` on the pre-1.0 `0.x` line. The first 0.x Release publishes `v0.1.0`. Deploy the pin; `:production` is a floating alias only.

semantic-release last-release detection uses git tags matching `vX.Y.Z`. It does not read `pyproject.toml`, the changelog, or GHCR. After retired `v1.*` tags are deleted, the next Release is `0.1.0`. Until that image exists, leftover GHCR tags from the retired 1.x line may still be pullable (`v1.4.0`, `latest`, `production`). The Release workflow refuses a published version outside the `0.x` line.

## Production compose

```bash
docker network create jager_network || true
export DAPP_IMAGE_TAG=v0.1.0
export DAPP_API_KEY=... MOTHERDUCK_TOKEN=...
export POSTGRES_PASSWORD=... LAKE_S3_ACCESS_KEY=... LAKE_S3_SECRET_KEY=...
docker compose -f docker-compose.production.yml -p dapp pull
docker compose -f docker-compose.production.yml -p dapp up -d
curl -fsS http://localhost:8000/healthz
curl -fsS http://localhost:8000/readyz
```

Core production secret **names** for the brain and lake: `DAPP_API_KEY`, `POSTGRES_PASSWORD`, `LAKE_S3_ACCESS_KEY`, `LAKE_S3_SECRET_KEY`. Inject at deploy time. Do not commit values or write them to a host `.env` from this repo.

`MOTHERDUCK_TOKEN` is required when you run ingest, transform, or offload jobs. Shipped `docker-compose.production.yml` still interpolates `MOTHERDUCK_TOKEN` as required at compose start (`:?MOTHERDUCK_TOKEN is required`). Local `docker-compose.yml` allows an empty token (`${MOTHERDUCK_TOKEN:-}`).

Production `dapp-db` is internal-only (no host publish). `dapp-duckdb-ui` is local compose only. Both stacks attach to external `jager_network`.

`/readyz` still needs `LAKE_S3_*` and pgvector (`DATABASE_URL`, compose-built from `POSTGRES_PASSWORD`). It does not prove MotherDuck connectivity.

## Docs site

Product docs publish to [GitHub Pages](https://data-biz-ai-consultancy.github.io/DAPP/) from this repo. Local preview: `cd website && npm ci && npm start`.

See [getting started](./getting-started.md) for the local stack and the [changelog](./changelog.md) for the 0.1.0 version story.

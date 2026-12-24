---
sidebar_position: 4
title: Getting started
---

# Getting started

Get the private brain running on your machine, then teach it one memory.

You need Docker, Docker Compose, and a clone of this repo. Managed analytics is optional. Skip it for this first loop.

## Compose up

```bash
cp .env.example .env
# Set DAPP_API_KEY in .env. Never commit .env.
docker network create jager_network || true
docker compose up -d --build
```

Create `jager_network` once. Compose attaches the API, pgvector memories, and the private lake to that network.

When the stack is ready:

```bash
curl http://localhost:8000/healthz
curl http://localhost:8000/readyz
```

`/readyz` succeeding means the lake and memories are up.

## Remember something

Send the same `DAPP_API_KEY` you set in `.env`.

```bash
export DAPP_API_KEY=change-me-local-only

curl -X POST http://localhost:8000/memory/ingest \
  -H "X-API-Key: $DAPP_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "ingested_by": "local",
    "ingested_by_name": "Local builder",
    "items": [
      {
        "title": "DAPP first memory",
        "content": "DAPP is the private brain for any AI.",
        "taxonomy": "semantic"
      }
    ]
  }'

curl -H "X-API-Key: $DAPP_API_KEY" \
  "http://localhost:8000/memory/search?query=private%20brain"
```

Memory `taxonomy` is required: `episodic`, `semantic`, `procedural`, or `sensory`.

Then open Knowledge Explorer at [http://localhost:8000/face](http://localhost:8000/face) and paste the same `DAPP_API_KEY`. If the map is empty, ingest memories first.

## Or query the lake

```bash
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8000/lake/health
```

Attach Hermes, Claude, or any HTTP client with that same key. Interactive API docs: `http://localhost:8000/docs`.

## Next

- [Who it is for](./icp.md)
- [Why DAPP](./usp.md)
- [Private brain](./features/private-brain.md)
- [Ontology](./features/ontology.md)
- [Private lake](./features/private-lake.md)
- [Private analytics](./features/private-analytics.md)
- [Attach any AI](./features/ai-first.md)
- [Operators](./operators.md) for GHCR pins and production compose

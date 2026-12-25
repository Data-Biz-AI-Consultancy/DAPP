---
sidebar_position: 2
title: Getting started
---

# Getting started

Pull the DAPP image from GHCR, start the stack on your machine, then point any AI agent at the OpenAPI docs and let it start working.

You need Docker and Docker Compose. Clone this repo for the production compose file and database init scripts. The API itself comes from GHCR. MotherDuck warehouse jobs are optional.

Image: `ghcr.io/data-biz-ai-consultancy/dapp`

Pin: `ghcr.io/data-biz-ai-consultancy/dapp:v0.1.0`

## Pull and deploy

```bash
git clone https://github.com/Data-Biz-AI-Consultancy/DAPP.git
cd DAPP

export DAPP_IMAGE_TAG=v0.1.0
export DAPP_API_KEY=replace-with-a-long-random-key
export POSTGRES_PASSWORD=replace-with-a-db-password
export LAKE_S3_ACCESS_KEY=replace-with-a-lake-key
export LAKE_S3_SECRET_KEY=replace-with-a-lake-secret
export MOTHERDUCK_TOKEN=...

docker pull ghcr.io/data-biz-ai-consultancy/dapp:${DAPP_IMAGE_TAG}
docker compose -f docker-compose.production.yml -p dapp pull
docker compose -f docker-compose.production.yml -p dapp up -d
```

`DAPP_IMAGE_TAG=v0.1.0` pins the first product release. `:production` and `:latest` are floating aliases. Deploy the pin.

Production compose currently requires `MOTHERDUCK_TOKEN` at start even when you skip warehouse jobs. `/readyz` does not prove MotherDuck connectivity. Warehouse token rules live on [MotherDuck](./motherduck.md).

When the stack is ready:

```bash
curl -fsS http://localhost:8000/healthz
curl -fsS http://localhost:8000/readyz
```

`/readyz` succeeding means the lake and memories are up. `/healthz` is liveness. Both probes need no API key.

| Method | Path | Role |
|--------|------|------|
| `GET` | `/healthz` | Liveness (OpenAPI **health**) |
| `GET` | `/readyz` | Lake `LAKE_S3_*` + pgvector memories |

## Point any AI at OpenAPI

After the stack is up, give any AI agent the OpenAPI URL and `DAPP_API_KEY`, then let it start working. The agent reads the live contract and calls the authenticated HTTP API.

| URL | Role |
|-----|------|
| `http://localhost:8000/openapi.json` | Machine-readable OpenAPI spec |
| `http://localhost:8000/docs` | Swagger UI for a person |
| `http://localhost:8000/redoc` | ReDoc for a person |

`/openapi.json`, `/docs`, and `/redoc` are public. Product routes need `DAPP_API_KEY` via `X-API-Key` or `Authorization: Bearer`.

Tell the agent:

1. Read `http://localhost:8000/openapi.json`.
2. Load `DAPP_API_KEY` from the environment or from a local uncommitted file (see below).
3. Call the API with that key.

Hermes is first-class for open-source and self-hosted users. Claude is also first-class. Codex, Cursor, ChatGPT, n8n, local agents, and similar callers use the same contract. Callers never receive Postgres, lake, or warehouse credentials.

HTTP is the live attach path today. MCP is planned LATER. There is no `/mcp` route.

The OpenAPI the agent reads is the spec of the running image. Pin `v0.1.0` serves memories, skills, soul, state, lake, and optional warehouse routes. Ontology HTTP and DAPP Face `/face` are in newer builds. See [Who DAPP is for](./icp.md) and the [changelog](./changelog.md).

Shipped path list: [API](./api.md). Header rules: [Authentication](./authentication.md). Feature pages keep the product detail.

## Pass the API key securely

The agent needs `DAPP_API_KEY` to call product routes. Keep the value in the environment or in a local uncommitted file. Tell the agent where to read it. Keep the key out of chat, committed files, and logs.

**Preferred: environment variable**

Export the same `DAPP_API_KEY` you used for compose, then start the agent in that environment so it inherits the variable:

```bash
export DAPP_API_KEY=replace-with-a-long-random-key
# Start Hermes, Claude Code, Codex, Cursor, or another local agent from this shell.
```

Local and self-hosted agents typically read process environment variables: Hermes, Claude Code, Codex CLI, Cursor, n8n on the same machine, and similar local HTTP clients. n8n should store the key as a credential.

**Also fine: a local uncommitted file**

Keep the key in `.env` (gitignored) or another local file the agent can read. Tell the agent the file path and the variable name `DAPP_API_KEY`. Never commit that file.

```bash
# Local development only. Never commit .env.
# Tell the agent: read DAPP_API_KEY from .env in the DAPP checkout.
```

**Hosted chat**

A hosted browser chat such as ChatGPT typically cannot read the operator's local environment. Use that product's credential store when one exists, and keep the key out of the chat transcript.

Swagger **Authorize** on `/docs` is for a person trying routes in the browser. Agents should read `DAPP_API_KEY` from the environment or the local file, then send `X-API-Key` or Bearer.

## Optional: create a DAPP skill first

Recommended, and optional: after the agent reads OpenAPI, ask it to create a DAPP skill with `POST /skills`. A `SKILL.md` that records the base URL, the auth headers, and the routes it will use makes later sessions better.

The skill body should tell later agents to read `DAPP_API_KEY` from the environment or the local uncommitted file. Keep the key value out of the skill files. Skills live on the lake via `/skills`. See [private brain](./features/private-brain.md).

## Short smoke checks

These checks confirm the stack. The agent path above is the main next step.

```bash
curl -fsS http://localhost:8000/openapi.json >/dev/null
curl -H "X-API-Key: $DAPP_API_KEY" http://localhost:8000/lake/health
```

DAPP Face is the human window over the same API. Open [http://localhost:8000/face](http://localhost:8000/face) when the running image serves it, then paste `DAPP_API_KEY` in the Face UI. Face `/face` is in newer builds. Pin `v0.1.0` serves the API for agent attach. See [DAPP Face](./features/dapp-face.md).

## Image tags

| Tag | When |
|-----|------|
| `v0.1.0`, `0.1.0` | First product release pin |
| `production`, `latest` | Floating aliases for the latest production release |
| `staging`, `sha-<short>`, `sha-<full>` | After CI passes on push to `main` |

This repository publishes images to GHCR. It does not deploy or hold host secrets. Inject secrets at deploy time. Keep values out of git.

Core secret names: `DAPP_API_KEY`, `POSTGRES_PASSWORD`, `LAKE_S3_ACCESS_KEY`, `LAKE_S3_SECRET_KEY`. Production compose also requires `MOTHERDUCK_TOKEN` at start.

Production `dapp-db` is internal-only (no host publish). Callers reach DAPP on the published API port. `/readyz` still needs `LAKE_S3_*` and pgvector (`DATABASE_URL`, compose-built from `POSTGRES_PASSWORD`).

## Develop from source

Contributors can build the API locally instead of pulling GHCR:

```bash
cp .env.example .env
# Set DAPP_API_KEY in .env. Never commit .env.
docker compose up -d --build
```

Local compose also serves a DuckDB UI. Production compose leaves that sidecar out.

Product docs publish to [GitHub Pages](https://data-biz-ai-consultancy.github.io/DAPP/) from this repo. Local preview: `cd website && npm ci && npm start`.

## Next

- [Integrations](./integrations.md)
- [Authentication](./authentication.md)
- [API](./api.md)
- [Managed analytics](./managed-analytics.md)
- [MotherDuck](./motherduck.md)
- [MCP](./mcp.md)
- [Who DAPP is for](./icp.md)
- [Private brain](./features/private-brain.md)
- [Ontology](./features/ontology.md)
- [DIKW](./features/dikw.md)
- [Private lake](./features/private-lake.md)
- [Artifacts](./features/artifacts.md)
- [Private analytics](./features/private-analytics.md)
- [DAPP Face](./features/dapp-face.md)
- [Design](./design.md)
- [Roadmap](./roadmap.md)

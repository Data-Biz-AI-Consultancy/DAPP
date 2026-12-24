# Contributing

Thanks for helping with DAPP — the private brain for any AI, plus the private lake that brain can see. Open source. Runs on your machine. Other apps still talk to DAPP only over authenticated HTTP.

Product docs: [https://data-biz-ai-consultancy.github.io/DAPP/](https://data-biz-ai-consultancy.github.io/DAPP/)

Who DAPP is for: [`docs/ICP.md`](docs/ICP.md). Positioning claims: [`docs/USP.md`](docs/USP.md). Brand system: [`docs/DESIGN.md`](docs/DESIGN.md). When product positioning changes, keep those files, this repo’s docs, skills, and the public docs site in sync.

## Setup

```bash
cp .env.example .env
pip install -r requirements.txt
pytest
```

`pytest` invokes Node for the pre-1.0 semantic-release plugin tests, including a dry-run that checks later semantic-release steps observe `0.1.0`. Install the pinned toolchain with `npm ci --prefix .github/semantic-release`. Optional live pgvector tests: set `DAPP_TEST_DATABASE_URL` to a throwaway database on `pgvector/pgvector:1.0.0-pg15`. CI always sets that URL. The CI workflow also builds the Docusaurus site under [`website/`](website/).

DAPP Face Knowledge Explorer is served by the API at `/face` after a local build:

```bash
npm ci --prefix face
npm run build --prefix face
```

The Docker image builds Face in a Node stage. Local `uvicorn` serves `/face` when `face/dist` exists.

`.env` is local-only. Never commit it, and never put real secrets in issues, pull requests, or logs.

## Pull requests

1. Keep changes focused.
2. Add or update tests when behavior changes.
3. Update [`README.md`](README.md), colocated READMEs, matching [`.agents/skills/`](.agents/skills/) runbooks, and the Docusaurus sources under [`website/`](website/) in the same change. Public docs: [https://data-biz-ai-consultancy.github.io/DAPP/](https://data-biz-ai-consultancy.github.io/DAPP/).
4. Keep shipped vs planned labeling accurate. Remaining Face screens are NOW. DIKW Private Brain and artifacts are NEXT. MCP and hierarchical taxonomy are LATER. Do not document those items as live until they ship. Ontology is shipped (`/ontology/*`). Face Knowledge Explorer is shipped at `/face`.
5. Use relative paths in project markdown files.

## Architecture

DAPP owns the private brain (pgvector memories, skills, soul, state, ontology), the private lake, optional MotherDuck DWH attach, Hermes lake planes, and the authenticated HTTP API. Other apps call DAPP over HTTP with `DAPP_API_KEY`. See [`AGENTS.md`](AGENTS.md).

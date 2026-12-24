# Contributing

Thanks for helping with DAPP.

## Setup

```bash
cp .env.example .env
pip install -r requirements.txt
pytest
```

Optional live pgvector tests: set `DAPP_TEST_DATABASE_URL` to a throwaway database on `pgvector/pgvector:1.0.0-pg15`. CI always sets that URL.

`.env` is local-only. Never commit it, and never put real secrets in issues, pull requests, or logs.

## Pull requests

1. Keep changes focused.
2. Add or update tests when behavior changes.
3. Update [`README.md`](README.md), colocated READMEs, and matching [`.agents/skills/`](.agents/skills/) runbooks in the same change.
4. Use relative paths in project markdown files.

## Architecture

DAPP owns pgvector memories, the private lake, MotherDuck OLAP control plane, Hermes lake planes (skills/state/soul), and the authenticated HTTP API. Other apps call DAPP over HTTP with `DAPP_API_KEY`. See [`AGENTS.md`](AGENTS.md).

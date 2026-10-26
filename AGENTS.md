# AGENTS.md

## Vibe Coding Instructions & Core Rules

### 1. Documentation & Skill Integrity (Mandatory)
- Keep root [`README.md`](README.md) and [`.agents/skills/`](.agents/skills/) runbooks up to date with every architectural or API change.
- Use relative Markdown paths for file links, never absolute `file:///` URIs.

### 2. Architectural Boundary (Mandatory)
- **DAPP owns**: dedicated pgvector Postgres, MotherDuck control plane (OLAP + ML), and the public HTTP API for both.
- **DAPP does not own**: n8n orchestration, CDB CRM, or Jager application workflows.
- Other apps interact **only via authenticated API** (`X-API-Key`). No shared DB credentials with Jager or CDB.
- MCP servers are deferred; do not add them without an explicit decision.

### 3. Secrets & Local Environment Discipline (Mandatory)
- `.env` is for local development only and must never be committed.
- Never log plain-text API keys or MotherDuck tokens.
- In production, secrets are injected by Jager-Deployment / the host.

### 4. Code Quality
- Prefer exact dependency pins in `pyproject.toml` / `requirements.txt`.
- Files should stay under ~400–500 lines; split modules when approaching that limit.
- Ensure files end with exactly one trailing newline.

## Skills Index

- **[dapp-data-plane](.agents/skills/dapp-data-plane/SKILL.md)**: VectorDB + MotherDuck OLAP/ML control plane, ports, env contract, and caller integration.

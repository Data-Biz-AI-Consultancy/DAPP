# DAPP docs site

Docusaurus 3 site for [DAPP (Data App)](https://github.com/Data-Biz-AI-Consultancy/DAPP). DAPP is the private brain for any AI. Open source. Runs on your machine.

The homepage sells that story: one-liner, three primary cards (private brain, private lake, private analytics), the 60-second loop, a smaller secondary row for DAPP Face and MotherDuck, Get started / GitHub, then the Face gallery. Features docs follow those same names. Ontology and DIKW pages sit under Private brain. Artifacts sits under Private lake. Private analytics stays the lake plus DuckDB default. The first sidebar page is Who DAPP is for. It covers the story, Principles, the people DAPP helps, and the Why DAPP claims in business language. Getting started stays the next step. Old Intro and Why DAPP URLs redirect to that page. Getting started pulls the GHCR image, deploys the stack, then points any AI agent at the OpenAPI docs. The API key is passed through the environment or a local uncommitted file. Creating a DAPP skill first is optional. Integrations sits after Features and groups Authentication, API, Managed analytics, MotherDuck, and MCP. Managed analytics is the optional warehouse attach when a job needs scale. MotherDuck is the shipped optional warehouse attach. The parent page lives at `/docs/managed-analytics`. Old `/docs/features/managed-analytics` and `/docs/dwh` redirect there. Old Architecture, Operators, and AI first URLs redirect to Who DAPP is for or Getting started. The API page lists the shipped HTTP surface. MCP is planned LATER. A deeper warehouse control plane stays planned LATER. Feature pages keep the product detail. Repo source files are [`../docs/ICP.md`](../docs/ICP.md), [`../docs/USP.md`](../docs/USP.md), and [`../docs/DESIGN.md`](../docs/DESIGN.md). Roadmap and Changelog sit together in the sidebar. The public changelog is [`docs/changelog.md`](docs/changelog.md). Design sits under DAPP Face. The footer follows the same groups: Product (Who DAPP is for, Getting started), Features, Integrations (including Managed analytics and MotherDuck), Roadmap & changelog, and More (GitHub).

Published at [https://data-biz-ai-consultancy.github.io/DAPP/](https://data-biz-ai-consultancy.github.io/DAPP/).

```bash
cd website
npm ci
npm start
npm run build
```

CI runs that same `npm ci && npm run build` on pull requests and on `main` ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml) Docs build job, and [`.github/workflows/docs.yml`](../.github/workflows/docs.yml)).

Brand images live in `static/img/`: `dapp-face.svg` / `dapp-face.png`, `dapp-face-hero.svg` / `dapp-face-hero.png`, `favicon.svg` / `favicon.png` / `favicon.ico`, and the expression gallery under `static/img/dapp-face/`. The public gallery is on [`docs/design.md`](docs/design.md), nested under DAPP Face. The repo brand source is [`../docs/DESIGN.md`](../docs/DESIGN.md).

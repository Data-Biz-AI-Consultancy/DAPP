# DAPP docs site

Docusaurus 3 site for [DAPP (Data App)](https://github.com/Data-Biz-AI-Consultancy/DAPP). DAPP is the private brain for any AI. Open source. Runs on your machine.

The homepage sells that story: one-liner, three primary cards (private brain, private lake, private analytics), the 60-second loop, a smaller secondary row for DAPP Face (planned) and managed analytics, Get started / GitHub, then the Face gallery. Features docs follow those same names. HTTP attach stays a how-to outside Features. Repo source files are [`../docs/ICP.md`](../docs/ICP.md), [`../docs/USP.md`](../docs/USP.md), and [`../docs/DESIGN.md`](../docs/DESIGN.md). The public changelog is [`docs/changelog.md`](docs/changelog.md). Technical API and operator pages stay later in the sidebar.

Published at [https://data-biz-ai-consultancy.github.io/DAPP/](https://data-biz-ai-consultancy.github.io/DAPP/).

```bash
cd website
npm ci
npm start
npm run build
```

CI runs that same `npm ci && npm run build` on pull requests and on `main` ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml) Docs build job, and [`.github/workflows/docs.yml`](../.github/workflows/docs.yml)).

Brand images live in `static/img/`: `dapp-face.svg` / `dapp-face.png`, `dapp-face-hero.svg` / `dapp-face-hero.png`, `favicon.svg` / `favicon.png` / `favicon.ico`, and the expression gallery under `static/img/dapp-face/`. The public gallery is on [`docs/design.md`](docs/design.md). The repo brand source is [`../docs/DESIGN.md`](../docs/DESIGN.md).

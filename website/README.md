# DAPP docs site

Docusaurus 3 site for [DAPP (Data App)](https://github.com/Data-Biz-AI-Consultancy/DAPP). DAPP is the private brain for any AI. Open source. Runs on your machine.

Published at [https://data-biz-ai-consultancy.github.io/DAPP/](https://data-biz-ai-consultancy.github.io/DAPP/).

```bash
cd website
npm ci
npm start
npm run build
```

CI runs that same `npm ci && npm run build` on pull requests and on `main` ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml) Docs build job, and [`.github/workflows/docs.yml`](../.github/workflows/docs.yml)).

Brand images live in `static/img/`: `dapp-face.svg` / `dapp-face.png`, `dapp-face-hero.svg` / `dapp-face-hero.png`, `favicon.svg` / `favicon.png` / `favicon.ico`, and the expression gallery under `static/img/dapp-face/`. The public gallery is on [`docs/design.md`](docs/design.md).

---
name: dapp-ml-pipeline
description: >-
  Use this skill when developing or operating DAPP ML under src/ml: LinkedIn publishing
  timeslot (MotherDuck), stock predict/evaluate/backtest (ops Postgres via
  SOURCE_DATABASE_URL), FastAPI mount with X-API-Key, and the 1 use case 1 subfolder rule.
---

# DAPP Machine Learning Pipelines

ML lives under [`src/ml/`](../../../src/ml/) and is mounted onto the main FastAPI app in [`src/api/main.py`](../../../src/api/main.py) with `X-API-Key` on all ML routes. Colocated overview: [`src/ml/README.md`](../../../src/ml/README.md).

## Directory rules

Follow **1 use case, 1 subfolder**:

```
src/ml/
├── linkedin_publishing_timeslot/   ← dedicated use case
│   ├── train_pipeline.py
│   ├── predict_pipeline.py
│   └── nlp_features.py
├── main.py                         ← FastAPI router
├── train.py / predict.py / backtest.py   ← stock use case (flat today; prefer subfolder for new work)
└── utils.py                        ← MotherDuck helpers
```

Prefer new use cases as subpackages under `src/ml/<use_case>/`, not loose scripts at the ML root.

## Data sources

| Use case | Store | Env |
|----------|-------|-----|
| LinkedIn timeslot train/predict | MotherDuck | `MOTHERDUCK_TOKEN`, `MOTHERDUCK_DATABASE` |
| Stock `/predict`, `/evaluate`, `/backtest` | Ops Postgres | `SOURCE_DATABASE_URL` (falls back to `DATABASE_URL` in [`src/ml/main.py`](../../../src/ml/main.py)) |

Do not point stock yahoo/prediction schemas at the VectorDB unless intentionally testing; during extract, set `SOURCE_DATABASE_URL` to Jager ops Postgres.

## Authenticated endpoints

All require `X-API-Key` (see [dapp-api-auth](../dapp-api-auth/SKILL.md)).

| Method | Path | Notes |
|--------|------|--------|
| `POST` | `/predict` | Stock lag regression |
| `POST` | `/evaluate` | Backfill actuals on predictions |
| `POST` | `/backtest` | Stock model backtest |
| `POST` | `/linkedin-timeslot/train-validate` | Train + validate (MotherDuck) |
| `POST` | `/linkedin-timeslot/predict` | Write timeslot recommendations (MotherDuck) |

```bash
curl -X POST http://localhost:8002/linkedin-timeslot/predict \
  -H "X-API-Key: $DAPP_API_KEY"
```

## Tests

- Keep ML unit tests with mocked DB/MotherDuck connections under `tests/` (extend as routes land).
- Pin ML deps in [`requirements.txt`](../../../requirements.txt).
- After route or pipeline changes, run `pytest` from the repo root.

## Concurrent extract note

If another agent is still copying or refining ML into DAPP, prefer **additive** edits (new files, append-only docs). Do not revert existing `src/ml/` work.

Related: [dapp-data-plane](../dapp-data-plane/SKILL.md), [dapp-motherduck-olap](../dapp-motherduck-olap/SKILL.md).

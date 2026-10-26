# Machine Learning (DAPP)

Copied from Jager `src/dapp/ml`. Routes are mounted on the main FastAPI app (`src/api/main.py`) and require `X-API-Key`.

## Directory structure

- `linkedin_publishing_timeslot/` — LinkedIn timeslot train / predict / NLP features (MotherDuck)
- `main.py` — FastAPI router (`/predict`, `/evaluate`, `/backtest`, `/linkedin-timeslot/*`)
- `train.py` / `predict.py` / `backtest.py` — stock prediction (ops Postgres schemas)
- `utils.py` — MotherDuck helpers for feature / training / prediction schemas

## Endpoints (all authenticated)

| Method | Path | Notes |
|--------|------|--------|
| `POST` | `/predict` | Stock lag regression (needs `SOURCE_DATABASE_URL` / yahoo schemas) |
| `POST` | `/evaluate` | Backfill actual close prices on predictions |
| `POST` | `/backtest` | Stock model backtest |
| `POST` | `/linkedin-timeslot/train-validate` | Train + validate timeslot models (MotherDuck) |
| `POST` | `/linkedin-timeslot/predict` | Write timeslot recommendations (MotherDuck) |

## Data sources

- **LinkedIn timeslot** — MotherDuck (`MOTHERDUCK_TOKEN` / `MOTHERDUCK_DATABASE`)
- **Stock predict/evaluate/backtest** — ops Postgres via `SOURCE_DATABASE_URL` (falls back to `DATABASE_URL`)

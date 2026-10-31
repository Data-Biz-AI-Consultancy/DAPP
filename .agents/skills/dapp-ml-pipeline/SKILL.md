---
name: dapp-ml-pipeline
description: >-
  Historical note: DAPP ML under src/ml (LinkedIn timeslot, stock predict) was
  removed — no active use case. Do not re-add without an explicit product decision.
---

# DAPP Machine Learning Pipelines — retired

**Status:** `src/ml/` is **not** in the tree. LinkedIn timeslot and stock
predict/evaluate/backtest routes are no longer mounted on the FastAPI app.

If ML returns later:

1. Recreate under `src/ml/<use_case>/` (1 use case, 1 subfolder).
2. Mount with `X-API-Key` from [`src/api/main.py`](../../../src/api/main.py).
3. Restore this skill with endpoints, env (`MOTHERDUCK_*` vs `SOURCE_DATABASE_URL`), and tests.
4. Re-enable Jager n8n under `src/n8n/workflows/ml/` only after DAPP routes exist again.

Related: [dapp-data-plane](../dapp-data-plane/SKILL.md), [dapp-api-auth](../dapp-api-auth/SKILL.md).

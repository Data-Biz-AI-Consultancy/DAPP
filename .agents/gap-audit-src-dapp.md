# Gap audit: Jager `src/dapp` → DAPP

Working artifact for follow-on agents (plan: Direct MotherDuck ingestion).  
Relative links only. Do **not** treat this file as authority to rewrite/delete — implementers own those steps.

Repos compared:

- Jager: [`../Jager/src/dapp/`](../../Jager/src/dapp/) (sibling workspace)
- DAPP: [`../src/`](../src/)

Audit date: 2026-10-31.

---

## 1. File-level inventory — Jager `src/dapp/`

~95 tracked files under `src/dapp/` (excl. local `dbt/.user.yml`).

### `main.py` + packaging

| Path | Role |
|------|------|
| [`main.py`](../../Jager/src/dapp/main.py) | FastAPI: mounts ML router; `/run/ingest_*`, dbt, reverse_etl, OLTP triggers via subprocess |
| [`Dockerfile`](../../Jager/src/dapp/Dockerfile) | Jager dapp image |
| [`requirements.txt`](../../Jager/src/dapp/requirements.txt) / [`pyproject.toml`](../../Jager/src/dapp/pyproject.toml) | Deps |
| [`README.md`](../../Jager/src/dapp/README.md) | Package overview |
| [`common/utils.py`](../../Jager/src/dapp/common/utils.py) | Logging, `get_db_engine`, MotherDuck pipeline helpers |

### `olap/` — MotherDuck ingest + reverse ETL

| Path | Role |
|------|------|
| [`olap/ingest_buffer.py`](../../Jager/src/dapp/olap/ingest_buffer.py) | PG `s_buffer` → MD |
| [`olap/ingest_zernio.py`](../../Jager/src/dapp/olap/ingest_zernio.py) | PG `s_zernio` → MD |
| [`olap/ingest_linkedin.py`](../../Jager/src/dapp/olap/ingest_linkedin.py) | PG `s_linkedin` → MD |
| [`olap/ingest_nager.py`](../../Jager/src/dapp/olap/ingest_nager.py) | Nager HTTP API → MD (already API→MD) |
| [`olap/ingest_cdb.py`](../../Jager/src/dapp/olap/ingest_cdb.py) | CDB REST → MD |
| [`olap/ingest_substack.py`](../../Jager/src/dapp/olap/ingest_substack.py) | PG `s_substack` → MD (**Jager-only**; not wanted as MD) |
| [`olap/reverse_etl.py`](../../Jager/src/dapp/olap/reverse_etl.py) | MD `t_jager.*` → ops Postgres |
| [`olap/README.md`](../../Jager/src/dapp/olap/README.md) | Docs |

### `oltp/` — apps → ops Postgres collectors

| Path | Role |
|------|------|
| [`oltp/ingest_notion.py`](../../Jager/src/dapp/oltp/ingest_notion.py) | Notion → PG |
| [`oltp/ingest_notion_manual.py`](../../Jager/src/dapp/oltp/ingest_notion_manual.py) | Notion manual → PG |
| [`oltp/ingest_yahoo_finance.py`](../../Jager/src/dapp/oltp/ingest_yahoo_finance.py) | Yahoo → PG |
| [`oltp/ingest_eurostat_fx.py`](../../Jager/src/dapp/oltp/ingest_eurostat_fx.py) | Eurostat FX → PG |
| [`oltp/ingest_wordpress.py`](../../Jager/src/dapp/oltp/ingest_wordpress.py) | WordPress → PG |
| [`oltp/README.md`](../../Jager/src/dapp/oltp/README.md) | Docs |

### `dbt/` — MotherDuck transforms

- Config: [`dbt/dbt_project.yml`](../../Jager/src/dapp/dbt/dbt_project.yml), [`dbt/profiles.yml`](../../Jager/src/dapp/dbt/profiles.yml)
- Macro: [`dbt/macros/generate_schema_name.sql`](../../Jager/src/dapp/dbt/macros/generate_schema_name.sql)
- **39** model `.sql` files under `dbt/models/` (staging / intermediate / marts / t_jager / t_reporting) + YAML sources/tests
- Includes ML remnant: [`t_jager__ds_prediction__timeslot_recommends.sql`](../../Jager/src/dapp/dbt/models/t_jager/t_jager__ds_prediction__timeslot_recommends.sql)

### `ml/` — retired product surface

| Path | Role |
|------|------|
| [`ml/main.py`](../../Jager/src/dapp/ml/main.py), [`predict.py`](../../Jager/src/dapp/ml/predict.py), [`train.py`](../../Jager/src/dapp/ml/train.py), [`backtest.py`](../../Jager/src/dapp/ml/backtest.py), [`utils.py`](../../Jager/src/dapp/ml/utils.py) | FastAPI ML + helpers |
| [`ml/linkedin_publishing_timeslot/`](../../Jager/src/dapp/ml/linkedin_publishing_timeslot/) | Train/predict/NLP pipelines |
| [`ml/README.md`](../../Jager/src/dapp/ml/README.md) | Docs |

---

## 2. What already exists in DAPP (paths)

### API (replacement for Jager `main.py`)

| DAPP path | Notes |
|-----------|--------|
| [`src/api/main.py`](../src/api/main.py) | FastAPI + `X-API-Key` |
| [`src/api/routes/olap.py`](../src/api/routes/olap.py) | `/run/ingest_*`, dbt, reverse_etl aliases |
| [`src/api/routes/connectors.py`](../src/api/routes/connectors.py) | Notion / Substack connectors |
| [`src/api/routes/memory.py`](../src/api/routes/memory.py) | Memory stubs + deprecated ingest aliases |
| [`src/api/pipeline_runner.py`](../src/api/pipeline_runner.py) | `OLAP_PIPELINES` registry |

### OLAP ingest + reverse ETL

| DAPP path | Status vs plan |
|-----------|----------------|
| [`src/olap/data_ingestion/ingest_buffer.py`](../src/olap/data_ingestion/ingest_buffer.py) | Present — **still PG→MD** (rewrite) |
| [`src/olap/data_ingestion/ingest_zernio.py`](../src/olap/data_ingestion/ingest_zernio.py) | Present — **still PG→MD** (rewrite) |
| [`src/olap/data_ingestion/ingest_linkedin.py`](../src/olap/data_ingestion/ingest_linkedin.py) | Present — **still PG→MD** (rewrite) |
| [`src/olap/data_ingestion/ingest_eurostat.py`](../src/olap/data_ingestion/ingest_eurostat.py) | Present — **still PG→MD** via `schema_sync` (rewrite) |
| [`src/olap/data_ingestion/ingest_nager.py`](../src/olap/data_ingestion/ingest_nager.py) | API→MD — keep |
| [`src/olap/data_ingestion/ingest_cdb.py`](../src/olap/data_ingestion/ingest_cdb.py) | CDB REST→MD — keep |
| [`src/olap/data_ingestion/ingest_meetup.py`](../src/olap/data_ingestion/ingest_meetup.py) | API→MD — keep (DAPP-only vs Jager olap) |
| [`src/olap/data_ingestion/ingest_reddit.py`](../src/olap/data_ingestion/ingest_reddit.py) | API→MD — keep (DAPP-only) |
| [`src/olap/data_ingestion/ingest_yahoo_finance_md.py`](../src/olap/data_ingestion/ingest_yahoo_finance_md.py) | API→MD — keep (DAPP-only) |
| [`src/olap/data_ingestion/ingest_manual.py`](../src/olap/data_ingestion/ingest_manual.py) | PG view→MD — plan: **drop from schedule** (not rewrite target) |
| [`src/olap/data_ingestion/schema_sync.py`](../src/olap/data_ingestion/schema_sync.py) | Shared PG→MD helper (used by eurostat) |
| [`src/olap/reverse_etl.py`](../src/olap/reverse_etl.py) | Present — parity OK (import path only) |
| [`src/olap/dbt/`](../src/olap/dbt/) | Full tree — basename + content parity with Jager dbt |
| [`src/olap/README.md`](../src/olap/README.md), [`src/olap/data_ingestion/README.md`](../src/olap/data_ingestion/README.md) | Docs |

### Connectors / VectorDB (replace OLTP Notion + Substack-as-MD)

| DAPP path | Notes |
|-----------|--------|
| [`src/ai/connectors/notion/`](../src/ai/connectors/notion/) | ops / manual / vectordb modes |
| [`src/ai/connectors/substack.py`](../src/ai/connectors/substack.py) | RSS → VectorDB (not MotherDuck) |
| [`src/ai/vectordb/`](../src/ai/vectordb/) | pgvector schemas + Alembic |

### Shared utils / Docker (replace `common/`, Jager Dockerfile)

| DAPP path | Notes |
|-----------|--------|
| [`src/utils/`](../src/utils/) | `get_source_db_engine`, MotherDuck helpers |
| [`docker/`](../docker/) | DAPP compose/images (not under `src/dapp`) |

### Explicitly absent / retired in DAPP

- No `src/ml/` product code (see [`dapp-ml-pipeline`](skills/dapp-ml-pipeline/SKILL.md) — restore checklist only).
- No WordPress ingest.
- No MotherDuck `ingest_substack` (connectors only).

---

## 3. Port list

### 3.1 Missing dbt models (basename compare)

Compared `*.sql` basenames:

- Jager [`src/dapp/dbt`](../../Jager/src/dapp/dbt) vs DAPP [`src/olap/dbt`](../src/olap/dbt)
- Model SQL count (excl. macro): **39 = 39**
- Total SQL (incl. macro): **40 = 40**
- Set-diff Jager−DAPP: **empty**
- Set-diff DAPP−Jager: **empty**
- Content (`cmp`) of matching SQL + YAML basenames: **identical**

**Port N dbt models: 0.**

`dapp-dbt-parity` follow-on should still:

1. Confirm `dbt_project.yml` / `profiles.yml` / layer config match runtime needs.
2. Decide fate of ML remnant model present in **both** trees: `t_jager__ds_prediction__timeslot_recommends.sql` (and reverse_etl resource `timeslot_recommendations`) — candidate **drop** with ML, not a port gap.

### 3.2 Reverse ETL parity

| Check | Result |
|-------|--------|
| Line count | 242 / 242 |
| Functional body | Same resources / MD `t_jager.*` reads / PG writes |
| Diff | Import only: Jager `from common.utils` → DAPP `from utils` |

**Action:** no port. Keep DAPP copy; delete Jager copy with `src/dapp`. Optionally later strip timeslot reverse-ETL resource if ML tables are retired.

### 3.3 Ingest present only in Jager

| Jager-only | Verdict |
|------------|---------|
| [`olap/ingest_substack.py`](../../Jager/src/dapp/olap/ingest_substack.py) (PG `s_substack` → MD) | **Do not port to MD.** Replacement: [`src/ai/connectors/substack.py`](../src/ai/connectors/substack.py) + `POST /run/connectors/substack` |

DAPP has ingest scripts **not** under Jager `olap/` (already owned): meetup, reddit, yahoo_finance_md, eurostat (MD sync), manual, schema_sync.

---

## 4. Rewrite list — DAPP loaders still on Postgres

Confirmed: each calls `get_source_db_engine()` / `sync_schema_to_motherduck` and reads ops Postgres schemas.

| # | Loader | Path | Evidence | Target |
|---|--------|------|----------|--------|
| 1 | **buffer** | [`ingest_buffer.py`](../src/olap/data_ingestion/ingest_buffer.py) | `SELECT … FROM s_buffer.channels/posts` | Buffer API → MD `s_buffer` |
| 2 | **zernio** | [`ingest_zernio.py`](../src/olap/data_ingestion/ingest_zernio.py) | `SELECT … FROM s_zernio.*` | Zernio API → MD `s_zernio` |
| 3 | **linkedin** | [`ingest_linkedin.py`](../src/olap/data_ingestion/ingest_linkedin.py) | `SELECT … FROM s_linkedin.*` | LinkedIn API → MD `s_linkedin` |
| 4 | **eurostat** | [`ingest_eurostat.py`](../src/olap/data_ingestion/ingest_eurostat.py) | `sync_schema_to_motherduck(schema="s_euro_stat", …)` | Eurostat API → MD `s_euro_stat` (logic cues: Jager [`oltp/ingest_eurostat_fx.py`](../../Jager/src/dapp/oltp/ingest_eurostat_fx.py) + n8n collectors) |

**Rewrite N loaders: 4.**

Logic for rewrites today lives in DAPP PG loaders + Jager n8n [`data_ingestion/`](../../Jager/src/n8n/workflows/data_ingestion/) collectors (not only in Jager `olap/`, which are near-identical PG syncs aside from utils imports).

### Already API→MD (no rewrite)

`ingest_yahoo_finance_md`, `ingest_reddit`, `ingest_meetup`, `ingest_nager`, `ingest_cdb`.

### Related but not rewrite targets

| Item | Note |
|------|------|
| `ingest_manual` | Still PG; plan says **drop from MotherDuck schedule** |
| `schema_sync.py` | Remains useful only while any PG→MD sync survives; eurostat rewrite should stop needing it for that path |

Suggested rewrite order (plan): **buffer → zernio → eurostat → linkedin** (tests + compose env secrets on DAPP).

---

## 5. Drop list

Categories to remove with / because of deleting Jager `src/dapp` and minimizing n8n (implement in later todos — **not this audit**).

### 5.1 Entire Jager `src/dapp` tree (terminal todo `delete-src-dapp`)

Everything in §1 — FastAPI, olap copies, oltp, dbt copy, ml, common, Dockerfile, requirements.

### 5.2 ML (code + workflows + dbt remnant)

| Category | Examples |
|----------|----------|
| Jager ML package | [`src/dapp/ml/`](../../Jager/src/dapp/ml/) |
| n8n ML | [`linkedin_best_timeslot_train.json`](../../Jager/src/n8n/workflows/ml/linkedin_best_timeslot_train.json), `…_predict.json` |
| dbt / reverse_etl remnant (both repos) | `t_jager__ds_prediction__timeslot_recommends`; reverse_etl `timeslot_recommendations` |

DAPP: do not restore ML ([`dapp-ml-pipeline`](skills/dapp-ml-pipeline/SKILL.md)).

### 5.3 WordPress

| Category | Examples |
|----------|----------|
| Jager OLTP | [`oltp/ingest_wordpress.py`](../../Jager/src/dapp/oltp/ingest_wordpress.py) |
| n8n collector | [`data_ingestion_wordpress.json`](../../Jager/src/n8n/workflows/data_ingestion/data_ingestion_wordpress.json) |

### 5.4 PG collectors / apps→Postgres n8n track

Entire [`src/n8n/workflows/data_ingestion/`](../../Jager/src/n8n/workflows/data_ingestion/) (`data_ingestion_*.json` for buffer, zernio, linkedin, eurostat, meetup, reddit, yahoo, notion, substack, manual, wordpress, …) — replaced by DAPP API→MD + connectors.

Jager OLTP scripts under `src/dapp/oltp/` go away with the tree; Notion/manual live in DAPP connectors.

### 5.5 Jager-only MotherDuck Substack ingest

[`olap/ingest_substack.py`](../../Jager/src/dapp/olap/ingest_substack.py) — drop with tree; do not add to DAPP OLAP.

### 5.6 n8n OLAP consolidation candidates (`jager-n8n-minimize`)

| Drop / fold | Why |
|-------------|-----|
| [`motherduck_data_ingestion_nager.json`](../../Jager/src/n8n/workflows/olap/data_ingestion/motherduck_data_ingestion_nager.json) | Fold into jager MotherDuck workflow |
| Standalone [`olap_data_transformation_dbt_motherduck.json`](../../Jager/src/n8n/workflows/olap/data_transformation/olap_data_transformation_dbt_motherduck.json) | Prefer fold dbt after ingest |
| [`olap/reverse_etl/`](../../Jager/src/n8n/workflows/olap/reverse_etl/) workflow | Trigger from consolidated OLAP or drop if unused |
| [`motherduck_ops.json`](../../Jager/src/n8n/workflows/olap/motherduck_ops.json) | Keep only if still needed for share/DDL |

Keep product orchestration (ai_retrieval / ai_memory / ai_summary / cdb weekly / auto_eda) unless a later pass says otherwise.

### 5.7 Packaging duplicates

Jager `common/utils.py`, `Dockerfile`, `requirements.txt`, `pyproject.toml` — DAPP already has utils + docker.

---

## 6. Recommended order for parallel follow-ons

Matches plan implementation order. Agents can prepare in parallel; **merge/gate** as below.

| Order | Todo id | Focus | Gate / dependency |
|-------|---------|-------|-------------------|
| 1 | **dapp-api-md** | Rewrite 4 PG loaders → API→MD in DAPP; env secrets on DAPP; tests | Unblocks deleting PG collector dependency |
| 2 | **dapp-dbt-parity** | Confirm 0 missing models; optionally drop timeslot model + reverse_etl resource | Mostly verification; can run beside rewrites |
| 3 | **jager-n8n-minimize** | Delete `data_ingestion/` collectors, nager/ML JSONs; consolidate MotherDuck (±dbt); optional connectors workflow; README/skill sync | Prefer after rewrites so schedules only call working `/run/ingest_*` |
| 4 | **delete-src-dapp** | Remove entire Jager `src/dapp/`; retarget Jager README / AGENTS / skills to DAPP paths | **Last** — after DAPP parity + n8n no longer imports/triggers Jager dapp code |

This audit (`gap-audit`) is complete once this file is committed or handed to follow-ons.

---

## Quick counts (for handoff)

| Bucket | Count |
|--------|-------|
| **Port** missing dbt model basenames | **0** |
| **Rewrite** PG→MD loaders | **4** (buffer, zernio, linkedin, eurostat) |
| **Drop** categories | **7** (full `src/dapp`; ML; WordPress; PG n8n collectors; Substack-as-MD; n8n OLAP foldables; packaging/utils dupes) |
| Jager-only ingest (not ported) | **1** (`ingest_substack` → connectors) |
| reverse_etl port needed | **No** (import-path parity only) |

import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from src.api.auth import require_api_key
from src.api.routes import backup, config, lake, memory, olap, ontology, skills, state

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("dapp")

_OWNERSHIP_DESC = (
    "Ownership: MotherDuck analytics → `/run/*` (OLAP); "
    "private lake objects/ops → `/lake/*` (Lake); "
    "Hermes AI planes → `/memory/*` (pgvector), `/ontology/*`, `/skills/*`, `/state/*`, `/config/*`, "
    "`POST|GET /backup` (AI); "
    "probes → `/healthz`, `/readyz` (health). "
    "No lake↔MotherDuck backup plane. Clone Hermes via per-plane exports "
    "(`/memory/export`, `/state/export`, `/skills/download`, `/config/soul`); "
    "park archives on `/backup`. Paths stay stable for n8n."
)

OPENAPI_TAGS = [
    {
        "name": "OLAP",
        "description": (
            "MotherDuck control plane under `/run/*`. Use for analytics/CRM "
            "ingest, dbt-style transform, and MD→lake offload "
            "(`POST /run/offload` → `raw/olap-offload/{ts}/`). "
            "Requires `X-API-Key` or Bearer `DAPP_API_KEY`. "
            "Not Hermes park-upload (`POST /backup`) and not generic lake object I/O "
            "(`/lake/*`). Common errors: 401 missing/invalid key; 400 bad source; "
            "503 lake not configured on offload."
        ),
    },
    {
        "name": "Lake",
        "description": (
            "Private S3/R2 lake under `/lake/*`: landing-zone objects (`raw/`), "
            "DuckDB SQL query, and lake config health. "
            "Requires API key. Use for PII/sensitive tabular landing and ad-hoc "
            "lake SQL — not Hermes memories/skills/state/soul (those are **AI**), "
            "and not MotherDuck jobs (**OLAP**). "
            "Common errors: 401; 400 validation; 404 missing object; "
            "503 `LAKE_S3_*` not configured."
        ),
    },
    {
        "name": "AI",
        "description": (
            "Hermes agent planes: `/memory/*` (pgvector ingest/search/export/knowledge-map), "
            "`/ontology/*` (vocabulary, resolve, lake-table mappings), "
            "`/skills/*`, `/state/*`, `/config/soul` on the lake under "
            "`hermes/{instance}/`, and park-only `POST|GET /backup`. "
            "Requires API key. Clone durability via per-plane exports; "
            "do not use OLAP offload or lake object APIs for agent state. "
            "Common errors: 401; 404 missing resource; 503 store/lake unavailable."
        ),
    },
    {
        "name": "health",
        "description": (
            "Public probes (no API key): `GET /healthz` process liveness; "
            "`GET /readyz` lake `LAKE_S3_*` configured and pgvector memories "
            "reachable (503 when not). "
            "For authenticated lake connectivity detail use `GET /lake/health`."
        ),
    },
]

# Path-prefix → OpenAPI tag (enforced in custom_openapi).
_OPENAPI_TAG_BY_PREFIX = (
    ("/run", "OLAP"),
    ("/lake", "Lake"),
    ("/backup", "AI"),
    ("/memory", "AI"),
    ("/ontology", "AI"),
    ("/skills", "AI"),
    ("/state", "AI"),
    ("/config", "AI"),
    ("/healthz", "health"),
    ("/readyz", "health"),
)


def _openapi_tag_for_path(path: str) -> str | None:
    for prefix, tag in _OPENAPI_TAG_BY_PREFIX:
        if path == prefix or path.startswith(prefix + "/"):
            return tag
    return None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    from src.ai.hermes_layout import memory_backend

    if memory_backend() == "postgres":
        try:
            from src.ai.vectordb.bootstrap import ensure_schema

            ensure_schema()
        except Exception:
            logger.warning("pgvector memories schema not ready at startup")
    yield


app = FastAPI(
    title="DAPP",
    lifespan=lifespan,
    description=(
        "Headless data control plane for agents and n8n: pgvector memories, "
        "private lake (Hermes skills/state/soul + PII landing) and MotherDuck OLAP.\n\n"
        "**Auth:** send `X-API-Key` or `Authorization: Bearer` with `DAPP_API_KEY` "
        "on every route except `/healthz`, `/readyz`, and the Face shell at `/face` "
        "(401 otherwise).\n\n"
        f"{_OWNERSHIP_DESC}\n\n"
        "Tags: **OLAP** `/run/*` · **Lake** `/lake/*` · **AI** "
        "`/memory/*` `/ontology/*` `/skills/*` `/state/*` `/config/*` `/backup` · "
        "**health** `/healthz` `/readyz`. "
        "MCP and ML are retired (not on this surface)."
    ),
    version=os.getenv("DAPP_VERSION", "0.1.0"),
    openapi_tags=OPENAPI_TAGS,
)


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
        tags=app.openapi_tags,
    )
    components = schema.setdefault("components", {})
    components["securitySchemes"] = {
        "ApiKeyAuth": {
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key",
            "description": "Shared secret from DAPP_API_KEY",
        },
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "description": "Same DAPP_API_KEY as a Bearer token",
        },
    }
    schema["security"] = [{"ApiKeyAuth": []}, {"BearerAuth": []}]
    for path in ("/healthz", "/readyz"):
        path_item = schema.get("paths", {}).get(path) or {}
        for operation in path_item.values():
            if isinstance(operation, dict):
                operation["security"] = []
    # Enforce the four OpenAPI ownership tags by path prefix.
    for path, path_item in (schema.get("paths") or {}).items():
        tag = _openapi_tag_for_path(path)
        if tag is None:
            continue
        for operation in path_item.values():
            if not isinstance(operation, dict):
                continue
            operation["tags"] = [tag]
    app.openapi_schema = schema
    return schema


app.openapi = custom_openapi


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    path = request.url.path
    method = request.method
    try:
        response = await call_next(request)
        logger.info(
            "%s %s -> %s (%.3fs)",
            method,
            path,
            response.status_code,
            time.time() - start,
        )
        return response
    except Exception:
        logger.exception("%s %s failed (%.3fs)", method, path, time.time() - start)
        raise


@app.get(
    "/healthz",
    tags=["health"],
    summary="Liveness probe",
)
async def healthz():
    """Process is up — no lake, MotherDuck, or auth checks.

    **When to use:** Kubernetes/compose liveness or a cheap ping that the API
    process is running. Prefer `/readyz` before calling lake/AI routes, and
    `GET /lake/health` (API key) for authenticated lake config detail.

    **Auth:** none.

    **Success:** `{status, service, version}` with HTTP 200.
    """
    return {
        "status": "ok",
        "service": "dapp",
        "version": os.getenv("DAPP_VERSION", "0.1.0"),
    }


@app.get(
    "/readyz",
    tags=["health"],
    summary="Readiness probe (lake + memories configured)",
)
async def readyz():
    """True when private lake `LAKE_S3_*` settings are present and loadable,
    and pgvector memories are reachable.

    **When to use:** Gate traffic before lake/AI/OLAP-offload work. Does not
    prove MotherDuck connectivity. For richer lake flags use `GET /lake/health`
    (requires API key).

    **Auth:** none.

    **Success:** `{status: ok, lake: configured, bucket, memory?}` · **503** when
    `LAKE_S3_*` missing, lake settings unreachable, or pgvector memories down.
    """
    from src.ai.hermes_layout import memory_backend
    from src.ai.memory.health import memory_ready
    from src.utils import lake_s3

    if not lake_s3.lake_configured():
        return JSONResponse(
            status_code=503,
            content={
                "status": "not_ready",
                "reason": "LAKE_S3_* not configured",
            },
        )
    try:
        # Lightweight check: settings load + optional head/list is expensive;
        # configuration completeness is enough for readiness (ops probe lake/health).
        settings = lake_s3.get_lake_settings()
        body = {
            "status": "ok",
            "service": "dapp",
            "lake": "configured",
            "bucket": settings.bucket,
        }
    except Exception as exc:
        logger.warning("readyz lake check failed: %s", type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "reason": "lake unreachable"},
        )

    if memory_backend() == "postgres":
        ready, reason = memory_ready()
        body["memory"] = "pgvector" if ready else "not_ready"
        if not ready:
            return JSONResponse(
                status_code=503,
                content={
                    "status": "not_ready",
                    "reason": reason or "pgvector memories not ready",
                    "lake": "configured",
                    "memory": "not_ready",
                },
            )
    return body


app.include_router(
    memory.router,
    prefix="/memory",
    tags=["AI"],
    dependencies=[Depends(require_api_key)],
)
app.include_router(
    ontology.router,
    prefix="/ontology",
    tags=["AI"],
    dependencies=[Depends(require_api_key)],
)
app.include_router(
    skills.router,
    prefix="/skills",
    tags=["AI"],
    dependencies=[Depends(require_api_key)],
)
app.include_router(
    state.router,
    prefix="/state",
    tags=["AI"],
    dependencies=[Depends(require_api_key)],
)
app.include_router(
    config.router,
    prefix="/config",
    tags=["AI"],
    dependencies=[Depends(require_api_key)],
)
app.include_router(
    lake.router,
    prefix="/lake",
    tags=["Lake"],
    dependencies=[Depends(require_api_key)],
)
app.include_router(
    backup.router,
    prefix="/backup",
    tags=["AI"],
    dependencies=[Depends(require_api_key)],
)
app.include_router(
    olap.router,
    prefix="/run",
    tags=["OLAP"],
    dependencies=[Depends(require_api_key)],
)

_FACE_DIST = Path(__file__).resolve().parents[2] / "face" / "dist"


@app.get("/face", include_in_schema=False)
async def face_redirect():
    """Send `/face` to the Knowledge Explorer shell."""
    return RedirectResponse(url="/face/")


if (_FACE_DIST / "index.html").is_file():
    app.mount(
        "/face",
        StaticFiles(directory=_FACE_DIST, html=True),
        name="face",
    )

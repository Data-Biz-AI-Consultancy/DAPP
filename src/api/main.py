import logging
import os
import time

from fastapi import Depends, FastAPI, Request
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse

from src.api.auth import require_api_key
from src.api.routes import backup, config, lake, memory, olap, skills, state

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("dapp")

_OWNERSHIP_DESC = (
    "Ownership: MotherDuck analytics → `/run/*` (OLAP); "
    "private lake objects/ops → `/lake/*` (Lake); "
    "Hermes AI planes → `/memory/*`, `/skills/*`, `/state/*`, `/config/*`, "
    "`POST|GET /backup` (AI); "
    "probes → `/healthz`, `/readyz` (health). "
    "No lake↔MotherDuck backup plane. Paths stay stable for n8n."
)

OPENAPI_TAGS = [
    {
        "name": "OLAP",
        "description": (
            "MotherDuck control plane: ingest, transform, and lake offload "
            "via `/run/*`."
        ),
    },
    {
        "name": "Lake",
        "description": (
            "Private lake objects and ops via `/lake/*`: objects, query, "
            "lake health probe (not Hermes durability — those are AI)."
        ),
    },
    {
        "name": "AI",
        "description": (
            "Hermes AI against the lake: `/memory/ingest|search|export`, "
            "`/skills/*`, `/state/*`, `/config/*`, `POST|GET /backup`."
        ),
    },
    {
        "name": "health",
        "description": "Liveness (`/healthz`) and readiness (`/readyz`) probes (no API key).",
    },
]

# Path-prefix → OpenAPI tag (enforced in custom_openapi).
_OPENAPI_TAG_BY_PREFIX = (
    ("/run", "OLAP"),
    ("/lake", "Lake"),
    ("/backup", "AI"),
    ("/memory", "AI"),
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


app = FastAPI(
    title="DAPP",
    description=(
        "Headless data control plane: private lake (Hermes agent data + PII) "
        "and MotherDuck OLAP.\n\n"
        "Authenticate with `X-API-Key` or `Authorization: Bearer` using `DAPP_API_KEY` "
        "(except `/healthz` and `/readyz`).\n\n"
        f"{_OWNERSHIP_DESC}\n\n"
        "OpenAPI tags: **OLAP** (`/run/*`), **Lake** (`/lake/*`), **AI** "
        "(`/memory/*`, `/skills/*`, `/state/*`, `/config/*`, `/backup`), "
        "**health** (`/healthz`, `/readyz`). "
        "MCP and ML are not part of the active surface."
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


@app.get("/healthz", tags=["health"])
async def healthz():
    """Liveness — process is up (no dependency checks)."""
    return {
        "status": "ok",
        "service": "dapp",
        "version": os.getenv("DAPP_VERSION", "0.1.0"),
    }


@app.get("/readyz", tags=["health"])
async def readyz():
    """Readiness — private lake S3 configured (and optionally reachable)."""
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
        return {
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


app.include_router(
    memory.router,
    prefix="/memory",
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

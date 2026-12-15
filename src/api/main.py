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

OPENAPI_TAGS = [
    {
        "name": "Data Ingestion",
        "description": "MotherDuck OLAP ingest (`GET /run/ingest/sources`, `POST /run/ingest`).",
    },
    {
        "name": "Data Transformation",
        "description": "OLAP transformation against MotherDuck (`POST /run/transform`).",
    },
    {
        "name": "export",
        "description": "MotherDuck → ops Postgres export (`POST /run/export`).",
    },
    {
        "name": "memory",
        "description": "Vector memory embed and search over pgvector.",
    },
    {
        "name": "skills",
        "description": (
            "File-based agent skill packages "
            "(list/get/upsert/download/delete/search/reindex)."
        ),
    },
    {
        "name": "state",
        "description": (
            "Durable agent working-memory KV (`state.agent_kv` on memories DB); "
            "separate from /memory and /skills."
        ),
    },
    {
        "name": "config",
        "description": (
            "Durable agent soul / system-prompt store (`config.soul` on memories DB); "
            "keyed by Hermes instance id."
        ),
    },
    {
        "name": "backup",
        "description": (
            "Assemble and upload a DAPP export archive (soul + memory + state + "
            "skills) to the private lake (`kind=dapp`). Server restore is out of scope."
        ),
    },
    {
        "name": "lake",
        "description": (
            "Private data lake: Hermes backups, landing objects under raw/, "
            "and Iceberg query scaffold."
        ),
    },
    {
        "name": "health",
        "description": "Liveness and readiness probes (no API key).",
    },
]

app = FastAPI(
    title="DAPP",
    description=(
        "Headless data control plane: pgvector memories and MotherDuck OLAP.\n\n"
        "Authenticate with `X-API-Key` or `Authorization: Bearer` using `DAPP_API_KEY` "
        "(except `/healthz` and `/readyz`).\n\n"
        "Groups: **Data Ingestion**, **Data Transformation**, **export**, "
        "**memory**, **skills**, **state**, **config**, **backup**, **lake**, "
        "**health**. "
        "Memory is HTTP-only (`/memory/*`); skills are file packages under `/skills`; "
        "durable agent KV under `/state`; soul config under `/config`; "
        "export backup under `/backup`; private lake under `/lake`; "
        "no MCP, connectors HTTP, or ML."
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
    """Readiness — VectorDB reachable when DATABASE_URL is set."""
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "reason": "DATABASE_URL not set"},
        )
    try:
        from sqlalchemy import create_engine, text

        engine = create_engine(database_url, pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "service": "dapp", "database": "up"}
    except Exception as exc:
        logger.warning("readyz database check failed: %s", type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "reason": "database unreachable"},
        )


app.include_router(
    memory.router,
    prefix="/memory",
    tags=["memory"],
    dependencies=[Depends(require_api_key)],
)
app.include_router(
    skills.router,
    prefix="/skills",
    tags=["skills"],
    dependencies=[Depends(require_api_key)],
)
app.include_router(
    state.router,
    prefix="/state",
    tags=["state"],
    dependencies=[Depends(require_api_key)],
)
app.include_router(
    config.router,
    prefix="/config",
    tags=["config"],
    dependencies=[Depends(require_api_key)],
)
app.include_router(
    backup.router,
    prefix="/backup",
    tags=["backup"],
    dependencies=[Depends(require_api_key)],
)
app.include_router(
    lake.router,
    prefix="/lake",
    tags=["lake"],
    dependencies=[Depends(require_api_key)],
)
app.include_router(
    olap.router,
    prefix="/run",
    dependencies=[Depends(require_api_key)],
)

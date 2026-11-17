import logging
import os
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from src.api.auth import enforce_api_key, require_api_key
from src.api.routes import connectors, memory, olap
from src.mcp.server import mcp, mcp_http_app

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("dapp")


def _is_mcp_path(path: str) -> bool:
    return path == "/mcp" or path.startswith("/mcp/")


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    # Mounted MCP sub-apps do not run their own lifespan.
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="DAPP",
    description="Headless data control plane: PG Vector memories, MCP, and MotherDuck OLAP",
    version=os.getenv("DAPP_VERSION", "0.1.0"),
    lifespan=_lifespan,
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    path = request.url.path
    method = request.method
    if _is_mcp_path(path):
        try:
            enforce_api_key(
                request.headers.get("x-api-key"),
                request.headers.get("authorization"),
            )
        except HTTPException as exc:
            logger.info(
                "%s %s -> %s (%.3fs)",
                method,
                path,
                exc.status_code,
                time.time() - start,
            )
            return JSONResponse(
                status_code=exc.status_code,
                content={"detail": exc.detail},
            )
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


@app.get("/healthz")
async def healthz():
    """Liveness — process is up (no dependency checks)."""
    return {
        "status": "ok",
        "service": "dapp",
        "version": os.getenv("DAPP_VERSION", "0.1.0"),
    }


@app.get("/readyz")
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
    olap.router,
    prefix="/run",
    tags=["olap"],
    dependencies=[Depends(require_api_key)],
)
app.include_router(
    connectors.router,
    prefix="/run/connectors",
    tags=["connectors"],
    dependencies=[Depends(require_api_key)],
)
# FastMCP serves streamable HTTP at /mcp. Mounting the sub-app at "/" keeps
# that path (a mount at /mcp would publish /mcp/mcp). Registered last so
# /healthz, /memory, and /run match first.
app.mount("/", mcp_http_app)

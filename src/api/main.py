import logging
import os
import time

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from src.api.auth import require_api_key
from src.api.routes import connectors, memory, olap

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("dapp")

app = FastAPI(
    title="DAPP",
    description="Headless data control plane: PG Vector memories + MotherDuck OLAP/ML",
    version=os.getenv("DAPP_VERSION", "0.1.0"),
)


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
        logger.warning("readyz database check failed: %s", exc)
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

try:
    from src.ml.main import app as ml_app

    app.include_router(
        ml_app.router,
        tags=["ml"],
        dependencies=[Depends(require_api_key)],
    )
    logger.info("Mounted ML routes with X-API-Key auth")
except Exception as exc:
    logger.warning("ML routes not mounted: %s", exc)

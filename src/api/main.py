import logging
import time

from fastapi import Depends, FastAPI, Request

from src.api.auth import require_api_key
from src.api.routes import memory, olap

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("dapp")

app = FastAPI(
    title="DAPP",
    description="Headless data control plane: PG Vector memories + MotherDuck OLAP/ML",
    version="0.1.0",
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
    return {"status": "ok", "service": "dapp"}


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

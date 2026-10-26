from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class StubJobResponse(BaseModel):
    status: str = "not_implemented"
    detail: str


@router.post("/ingest/{pipeline}", response_model=StubJobResponse)
async def run_ingest(pipeline: str) -> StubJobResponse:
    """Trigger a MotherDuck dlt ingest pipeline (moved from Jager src/dapp/olap later)."""
    return StubJobResponse(
        detail=f"OLAP ingest '{pipeline}' is stubbed; MotherDuck code lands in a later phase."
    )


@router.post("/dbt_build", response_model=StubJobResponse)
async def run_dbt_build() -> StubJobResponse:
    """Trigger dbt build against MotherDuck."""
    return StubJobResponse(detail="dbt_build is stubbed.")

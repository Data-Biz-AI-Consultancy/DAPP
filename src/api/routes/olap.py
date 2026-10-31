from fastapi import APIRouter

from src.api.pipeline_runner import OLAP_PIPELINES, run_dbt_build, run_olap_pipeline

router = APIRouter()


@router.get("/pipelines")
async def list_pipelines():
    return {
        "olap": sorted(OLAP_PIPELINES.keys()),
        "transforms": ["dbt_build", "dbt_transform"],
    }


@router.post("/ingest/{pipeline}")
async def run_ingest(pipeline: str):
    """Trigger a MotherDuck dlt ingest / reverse-ETL pipeline."""
    return run_olap_pipeline(pipeline)


# Jager-compatible aliases (n8n can point at DAPP without path rewrites yet)
@router.post("/ingest_buffer")
async def run_ingest_buffer():
    return run_olap_pipeline("ingest_buffer")


@router.post("/ingest_zernio")
async def run_ingest_zernio():
    return run_olap_pipeline("ingest_zernio")


@router.post("/ingest_linkedin")
async def run_ingest_linkedin():
    return run_olap_pipeline("ingest_linkedin")


@router.post("/ingest_substack")
async def run_ingest_substack():
    return run_olap_pipeline("ingest_substack")


@router.post("/ingest_nager")
async def run_ingest_nager():
    return run_olap_pipeline("ingest_nager")


@router.post("/ingest_cdb")
async def run_ingest_cdb():
    return run_olap_pipeline("ingest_cdb")


@router.post("/ingest_cdp")
async def run_ingest_cdp():
    return run_olap_pipeline("ingest_cdb")


@router.post("/ingest_reddit")
async def run_ingest_reddit():
    return run_olap_pipeline("ingest_reddit")


@router.post("/ingest_meetup")
async def run_ingest_meetup():
    return run_olap_pipeline("ingest_meetup")


@router.post("/ingest_eurostat")
async def run_ingest_eurostat():
    return run_olap_pipeline("ingest_eurostat")


@router.post("/ingest_wordpress_md")
async def run_ingest_wordpress_md():
    return run_olap_pipeline("ingest_wordpress_md")


@router.post("/ingest_yahoo_finance_md")
async def run_ingest_yahoo_finance_md():
    return run_olap_pipeline("ingest_yahoo_finance_md")


@router.post("/ingest_notion_md")
async def run_ingest_notion_md():
    return run_olap_pipeline("ingest_notion_md")


@router.post("/ingest_manual")
async def run_ingest_manual():
    return run_olap_pipeline("ingest_manual")


@router.post("/reverse_etl")
async def run_reverse_etl():
    return run_olap_pipeline("reverse_etl")

@router.post("/dbt_build")
@router.post("/dbt_transform")
async def run_dbt_transform():
    """Trigger dbt build against MotherDuck (alias: dbt_transform for Jager parity)."""
    return run_dbt_build()

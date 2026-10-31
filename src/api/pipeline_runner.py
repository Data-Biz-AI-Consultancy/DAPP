import logging
import subprocess
import time
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import HTTPException

logger = logging.getLogger("dapp.pipeline")

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = REPO_ROOT / "src"

_DI = "olap/data_ingestion"

OLAP_PIPELINES = {
    "ingest_buffer": ["python", f"{_DI}/ingest_buffer.py"],
    "ingest_zernio": ["python", f"{_DI}/ingest_zernio.py"],
    "ingest_linkedin": ["python", f"{_DI}/ingest_linkedin.py"],
    "ingest_substack": ["python", f"{_DI}/ingest_substack.py"],
    "ingest_nager": ["python", f"{_DI}/ingest_nager.py"],
    "ingest_cdb": ["python", f"{_DI}/ingest_cdb.py"],
    "ingest_cdp": ["python", f"{_DI}/ingest_cdb.py"],
    "ingest_reddit": ["python", f"{_DI}/ingest_reddit.py"],
    "ingest_meetup": ["python", f"{_DI}/ingest_meetup.py"],
    "ingest_eurostat": ["python", f"{_DI}/ingest_eurostat.py"],
    "ingest_wordpress_md": ["python", f"{_DI}/ingest_wordpress_md.py"],
    "ingest_yahoo_finance_md": ["python", f"{_DI}/ingest_yahoo_finance_md.py"],
    "ingest_notion_md": ["python", f"{_DI}/ingest_notion_md.py"],
    "ingest_manual": ["python", f"{_DI}/ingest_manual.py"],
    "reverse_etl": ["python", "olap/reverse_etl.py"],
}

# dbt is OLAP-only — project lives under src/olap/dbt
DBT_CMD = [
    "dbt",
    "build",
    "--project-dir",
    "olap/dbt",
    "--profiles-dir",
    "olap/dbt",
]

def run_pipeline_command(cmd: List[str], pipeline_name: str) -> Dict:
    logger.info(
        "===> [DAPP EXECUTION START] pipeline=%s cmd=%s cwd=%s",
        pipeline_name,
        " ".join(cmd),
        SRC_ROOT,
    )
    start_time = time.time()
    try:
        result = subprocess.run(
            cmd,
            cwd=str(SRC_ROOT),
            capture_output=True,
            text=True,
            check=True,
            env=_pipeline_env(),
        )
        duration = time.time() - start_time
        logger.info(
            "===> [DAPP EXECUTION SUCCESS] pipeline=%s duration=%.2fs",
            pipeline_name,
            duration,
        )
        _log_output(pipeline_name, result.stdout, result.stderr)
        return {
            "status": "success",
            "pipeline": pipeline_name,
            "duration_seconds": round(duration, 2),
            "stdout": result.stdout,
            "stderr": result.stderr,
        }
    except subprocess.CalledProcessError as exc:
        duration = time.time() - start_time
        logger.error(
            "===> [DAPP EXECUTION FAILURE] pipeline=%s exit=%s duration=%.2fs",
            pipeline_name,
            exc.returncode,
            duration,
        )
        _log_output(pipeline_name, exc.stdout, exc.stderr, level="error")
        raise HTTPException(
            status_code=500,
            detail={
                "error": f"Pipeline '{pipeline_name}' execution failed",
                "exit_code": exc.returncode,
                "duration_seconds": round(duration, 2),
                "stdout": exc.stdout,
                "stderr": exc.stderr,
            },
        ) from exc
    except Exception as exc:
        duration = time.time() - start_time
        logger.error(
            "===> [DAPP UNEXPECTED ERROR] pipeline=%s error=%s duration=%.2fs",
            pipeline_name,
            exc,
            duration,
        )
        raise HTTPException(status_code=500, detail=str(exc)) from exc


def run_olap_pipeline(pipeline: str) -> Dict:
    cmd = OLAP_PIPELINES.get(pipeline)
    if not cmd:
        known = ", ".join(sorted(OLAP_PIPELINES))
        raise HTTPException(
            status_code=404,
            detail=f"Unknown OLAP pipeline '{pipeline}'. Known: {known}",
        )
    return run_pipeline_command(cmd, pipeline)


def run_dbt_build() -> Dict:
    return run_pipeline_command(DBT_CMD, "dbt_build")


def _pipeline_env() -> Dict[str, str]:
    import os

    env = os.environ.copy()
    # Ensure olap/oltp scripts resolve `utils` via sys.path (cwd=src).
    pythonpath = env.get("PYTHONPATH", "")
    parts = [str(SRC_ROOT)] + ([pythonpath] if pythonpath else [])
    env["PYTHONPATH"] = ":".join(parts)
    return env


def _log_output(
    pipeline_name: str,
    stdout: Optional[str],
    stderr: Optional[str],
    level: str = "info",
) -> None:
    log_fn = logger.error if level == "error" else logger.info
    if stdout:
        for line in stdout.strip().split("\n"):
            if line.strip():
                log_fn("  [%s STDOUT] %s", pipeline_name, line)
    if stderr:
        for line in stderr.strip().split("\n"):
            if line.strip():
                log_fn("  [%s STDERR] %s", pipeline_name, line)

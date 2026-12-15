import json
import logging
import os
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import HTTPException

logger = logging.getLogger("dapp.pipeline")

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = REPO_ROOT / "src"

_DI = "olap/data_ingestion"

# MotherDuck ingest sources (public API ids → internal scripts).
INGEST_SOURCES: Dict[str, Dict[str, str]] = {
    "buffer": {
        "description": "Buffer → MotherDuck",
        "dataset": "s_buffer",
        "script": f"{_DI}/ingest_buffer.py",
    },
    "zernio": {
        "description": "Zernio → MotherDuck",
        "dataset": "s_zernio",
        "script": f"{_DI}/ingest_zernio.py",
    },
    "linkedin": {
        "description": "LinkedIn Member Data Portability → MotherDuck",
        "dataset": "s_linkedin",
        "script": f"{_DI}/ingest_linkedin.py",
    },
    "nager": {
        "description": "Nager.Date holidays → MotherDuck",
        "dataset": "s_nager",
        "script": f"{_DI}/ingest_nager.py",
    },
    "cdb": {
        "description": "CDB/CDP REST → MotherDuck (use source=cdb; cdp alias removed)",
        "dataset": "s_cdb",
        "script": f"{_DI}/ingest_cdb.py",
    },
    "reddit": {
        "description": "Reddit RSS → MotherDuck",
        "dataset": "s_reddit",
        "script": f"{_DI}/ingest_reddit.py",
    },
    "meetup": {
        "description": "Meetup.com → MotherDuck",
        "dataset": "s_meetup",
        "script": f"{_DI}/ingest_meetup.py",
    },
    "eurostat": {
        "description": "Eurostat JSON-stat → MotherDuck",
        "dataset": "s_euro_stat",
        "script": f"{_DI}/ingest_eurostat.py",
    },
    "yahoo_finance": {
        "description": "Yahoo Finance chart API → MotherDuck",
        "dataset": "s_yahoo_finance",
        "script": f"{_DI}/ingest_yahoo_finance_md.py",
    },
    "manual": {
        "description": "Manual ops landing → MotherDuck",
        "dataset": "s_manual",
        "script": f"{_DI}/ingest_manual.py",
    },
}

# Internal OLAP transform engine (not part of the public API contract).
_TRANSFORM_CMD = [
    "dbt",
    "build",
    "--project-dir",
    "olap/dbt",
    "--profiles-dir",
    "olap/dbt",
]


def run_pipeline_command(
    cmd: List[str],
    pipeline_name: str,
    *,
    extra_env: Optional[Dict[str, str]] = None,
) -> Dict:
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
            env=_pipeline_env(extra_env),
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


def run_ingest(
    source: str,
    *,
    table: Optional[str] = None,
    options: Optional[Dict[str, Any]] = None,
) -> Dict:
    meta = INGEST_SOURCES.get(source)
    if not meta:
        known = ", ".join(sorted(INGEST_SOURCES))
        raise HTTPException(
            status_code=404,
            detail=f"Unknown ingest source '{source}'. Known: {known}",
        )
    extra: Dict[str, str] = {}
    if table:
        extra["DAPP_INGEST_TABLE"] = table
    if options:
        extra["DAPP_INGEST_OPTIONS"] = json.dumps(options)
    return run_pipeline_command(
        ["python", meta["script"]],
        source,
        extra_env=extra or None,
    )


def run_offload(
    *,
    tables: Optional[List[str]] = None,
    fmt: str = "parquet",
) -> Dict:
    """MotherDuck → private lake offload (``raw/olap-offload/{ts}/``).

    Not Hermes park-upload and not ops-Postgres reverse ETL.
    """
    from src.olap.offload import (
        OffloadNotConfiguredError,
        OffloadValidationError,
        run_offload as _run_offload,
    )

    logger.info(
        "===> [DAPP EXECUTION START] pipeline=offload tables=%s format=%s",
        tables or "(default)",
        fmt,
    )
    try:
        result = _run_offload(tables=tables, fmt=fmt)
    except OffloadNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except OffloadValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.error(
            "===> [DAPP UNEXPECTED ERROR] pipeline=offload error=%s",
            exc,
        )
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    logger.info(
        "===> [DAPP EXECUTION SUCCESS] pipeline=offload duration=%.2fs objects=%s",
        result.get("duration_seconds"),
        len(result.get("objects") or []),
    )
    return result


def run_transform() -> Dict:
    """Run OLAP data transformation against MotherDuck (internal dbt build)."""
    return run_pipeline_command(_TRANSFORM_CMD, "transform")


def _pipeline_env(extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    env = os.environ.copy()
    # Ensure olap/ai scripts resolve `utils` via sys.path (cwd=src).
    pythonpath = env.get("PYTHONPATH", "")
    parts = [str(SRC_ROOT)] + ([pythonpath] if pythonpath else [])
    env["PYTHONPATH"] = ":".join(parts)
    if extra:
        env.update(extra)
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

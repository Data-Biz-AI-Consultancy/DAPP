"""pipeline_runner unit tests (subprocess mocked)."""

import json
import subprocess
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from src.api import pipeline_runner as runner


def test_run_ingest_unknown():
    with pytest.raises(HTTPException) as exc:
        runner.run_ingest("nope")
    assert exc.value.status_code == 404


def test_run_pipeline_command_success():
    completed = MagicMock()
    completed.stdout = "hello"
    completed.stderr = ""
    with patch("src.api.pipeline_runner.subprocess.run", return_value=completed) as mocked:
        result = runner.run_pipeline_command(
            ["python", "-c", "print(1)"], "demo"
        )
    assert result["status"] == "success"
    assert result["pipeline"] == "demo"
    assert result["stdout"] == "hello"
    mocked.assert_called_once()
    assert mocked.call_args.kwargs["cwd"] == str(runner.SRC_ROOT)


def test_run_ingest_known_success():
    completed = MagicMock()
    completed.stdout = "done"
    completed.stderr = ""
    with patch("src.api.pipeline_runner.subprocess.run", return_value=completed) as mocked:
        result = runner.run_ingest("buffer", table="posts", options={"x": 1})
    assert result["status"] == "success"
    assert result["pipeline"] == "buffer"
    env = mocked.call_args.kwargs["env"]
    assert env["DAPP_INGEST_TABLE"] == "posts"
    assert json.loads(env["DAPP_INGEST_OPTIONS"]) == {"x": 1}


def test_run_transform_invokes_internal_engine():
    completed = MagicMock()
    completed.stdout = ""
    completed.stderr = ""
    with patch("src.api.pipeline_runner.subprocess.run", return_value=completed) as mocked:
        result = runner.run_transform()
    assert result["pipeline"] == "transform"
    assert mocked.call_args.args[0][0] == "dbt"
    assert mocked.call_args.kwargs["cwd"] == str(runner.SRC_ROOT)


def test_run_export_invokes_reverse_etl_script():
    completed = MagicMock()
    completed.stdout = ""
    completed.stderr = ""
    with patch("src.api.pipeline_runner.subprocess.run", return_value=completed) as mocked:
        result = runner.run_export()
    assert result["pipeline"] == "export"
    assert mocked.call_args.args[0] == runner.EXPORT_CMD


def test_pipeline_env_prepends_src_on_pythonpath(monkeypatch):
    monkeypatch.setenv("PYTHONPATH", "/existing")
    env = runner._pipeline_env()
    assert env["PYTHONPATH"].startswith(str(runner.SRC_ROOT))
    assert "/existing" in env["PYTHONPATH"]


def test_run_pipeline_command_unexpected_error():
    with patch(
        "src.api.pipeline_runner.subprocess.run",
        side_effect=OSError("spawn failed"),
    ):
        with pytest.raises(HTTPException) as exc:
            runner.run_pipeline_command(["python", "x"], "broken")
    assert exc.value.status_code == 500
    assert "spawn failed" in exc.value.detail


def test_run_pipeline_command_failure():
    err = subprocess.CalledProcessError(
        returncode=2, cmd=["python", "x"], output="out", stderr="boom"
    )
    err.stdout = "out"
    err.stderr = "boom"
    with patch("src.api.pipeline_runner.subprocess.run", side_effect=err):
        with pytest.raises(HTTPException) as exc:
            runner.run_pipeline_command(["python", "x"], "failing")
    assert exc.value.status_code == 500
    detail = exc.value.detail
    assert detail["exit_code"] == 2
    assert detail["stderr"] == "boom"

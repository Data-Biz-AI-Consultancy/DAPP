"""pipeline_runner unit tests (subprocess mocked)."""

import subprocess
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from src.api import pipeline_runner as runner


def test_run_olap_pipeline_unknown():
    with pytest.raises(HTTPException) as exc:
        runner.run_olap_pipeline("nope")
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

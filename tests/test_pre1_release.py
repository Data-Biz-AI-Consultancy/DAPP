"""Pre-1.0 versioning contract: plugin, pyproject, OpenAPI, release guard."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_TEST = ROOT / "tests" / "semantic_release_pre1.test.cjs"
PLUGIN_INTEGRATION_TEST = ROOT / "tests" / "semantic_release_pre1.integration.test.cjs"
RELEASE_RUNNER = ROOT / ".github" / "semantic-release-pre1-run.cjs"
PRE1_VERSION = "0.1.0"


def _git(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            "git",
            "-c",
            "user.name=dapp-test",
            "-c",
            "user.email=dapp-test@example.com",
            *args,
        ],
        cwd=cwd,
        check=check,
        capture_output=True,
        text=True,
    )


def _guard_run_script() -> str:
    text = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
    marker = "Guard pre-1.0 git tags"
    start = text.index(marker)
    rest = text[start:]
    run_at = rest.index("run: |")
    block = rest[run_at + len("run: |") :]
    lines: list[str] = []
    for line in block.splitlines()[1:]:
        if line.startswith("      - name:"):
            break
        if line.startswith("          "):
            lines.append(line[10:])
            continue
        if line.strip() == "":
            lines.append("")
            continue
        break
    script = "\n".join(lines).strip()
    assert script, "release workflow leftover-tag guard script is empty"
    assert "git tag -l" in script
    return script


def _clone_with_tags(tmp: Path, tags: tuple[str, ...]) -> Path:
    src = tmp / "src"
    bare = tmp / "origin.git"
    work = tmp / "work"
    tmp.mkdir(parents=True, exist_ok=True)
    src.mkdir()
    _git(src, "init")
    _git(src, "commit", "--allow-empty", "-m", "init")
    for tag in tags:
        _git(src, "tag", tag)
    subprocess.run(
        ["git", "clone", "--bare", str(src), str(bare)],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "clone", str(bare), str(work)],
        check=True,
        capture_output=True,
        text=True,
    )
    return work


def test_pyproject_version_is_pre1_first_release():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version = "([^"]+)"', text, re.M)
    assert match, "pyproject.toml must declare project version"
    assert match.group(1) == PRE1_VERSION


def test_api_version_defaults_to_pyproject_contract():
    main = (ROOT / "src/api/main.py").read_text(encoding="utf-8")
    assert f'os.getenv("DAPP_VERSION", "{PRE1_VERSION}")' in main
    expected = os.getenv("DAPP_VERSION", PRE1_VERSION)
    from src.api.main import app

    assert app.version == expected


def test_openapi_and_healthz_report_dapp_version(client):
    expected = os.getenv("DAPP_VERSION", PRE1_VERSION)
    health = client.get("/healthz").json()
    assert health["version"] == expected
    schema = client.get("/openapi.json").json()
    assert schema["info"]["version"] == expected


def test_releaserc_keeps_pre1_plugin_and_tag_format():
    config = json.loads((ROOT / ".releaserc.json").read_text(encoding="utf-8"))
    assert config["tagFormat"] == "v${version}"
    assert config["plugins"][0] == "./.github/semantic-release-pre1.cjs"
    analyzer = next(
        plugin
        for plugin in config["plugins"]
        if isinstance(plugin, list) and plugin[0] == "@semantic-release/commit-analyzer"
    )
    rules = analyzer[1]["releaseRules"]
    assert {"breaking": True, "release": "minor"} in rules


def _run_node_test(script: Path, expected: str) -> None:
    node = shutil.which("node")
    assert node, "node is required so CI can execute semantic-release-pre1 tests"
    toolchain = ROOT / ".github" / "semantic-release" / "node_modules" / "semantic-release"
    assert toolchain.is_dir(), (
        "npm ci --prefix .github/semantic-release is required so tests can drive "
        "the real semantic-release verifyRelease hook"
    )
    result = subprocess.run(
        [node, str(script)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert expected in result.stdout


def test_semantic_release_pre1_plugin_via_node():
    _run_node_test(PLUGIN_TEST, "semantic-release-pre1 tests passed")


def test_semantic_release_later_steps_observe_pre1_version():
    _run_node_test(
        PLUGIN_INTEGRATION_TEST,
        "semantic-release-pre1 integration tests passed",
    )


def test_release_workflow_guard_allows_only_0x_tags(tmp_path):
    script = _guard_run_script()
    allowed = _clone_with_tags(tmp_path / "ok", ("v0.1.0", "v0.2.3"))
    ok = subprocess.run(
        ["bash", "-c", script],
        cwd=allowed,
        capture_output=True,
        text=True,
        check=False,
    )
    assert ok.returncode == 0, ok.stdout + ok.stderr

    leftover = _clone_with_tags(tmp_path / "v1", ("v0.1.0", "v1.4.0"))
    blocked = subprocess.run(
        ["bash", "-c", script],
        cwd=leftover,
        capture_output=True,
        text=True,
        check=False,
    )
    assert blocked.returncode != 0
    combined = blocked.stdout + blocked.stderr
    assert "v1.4.0" in combined

    later = _clone_with_tags(tmp_path / "v10", ("v10.0.0",))
    blocked_later = subprocess.run(
        ["bash", "-c", script],
        cwd=later,
        capture_output=True,
        text=True,
        check=False,
    )
    assert blocked_later.returncode != 0
    assert "v10.0.0" in (blocked_later.stdout + blocked_later.stderr)


def test_ci_pytest_job_has_node_and_docs_build():
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    release = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
    assert "actions/setup-node@v4" in ci
    assert "npm ci --prefix .github/semantic-release" in ci
    assert "npm run build" in ci
    assert "working-directory: website" in ci
    assert "uv run pytest" in ci
    assert "actions/setup-node@v4" in release
    assert "Guard pre-1.0 git tags" in release
    assert "node .github/semantic-release-pre1-run.cjs" in release
    assert "cycjimmy/semantic-release-action" not in release
    runner = RELEASE_RUNNER.read_text(encoding="utf-8")
    assert "FIRST_RELEASE" in runner
    assert 'FIRST_PRE1_VERSION = "0.1.0"' in runner

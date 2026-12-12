"""File-based /skills routes."""

from __future__ import annotations

import io
import zipfile

import pytest

from src.ai.skills.factory import clear_skills_store_cache


@pytest.fixture
def skills_root(tmp_path, monkeypatch):
    root = tmp_path / "skills"
    root.mkdir()
    monkeypatch.setenv("SKILLS_ROOT", str(root))
    clear_skills_store_cache()
    yield root
    clear_skills_store_cache()


def _skill_md(name: str, description: str = "A test skill") -> str:
    return (
        f"---\nname: {name}\ndescription: {description}\n---\n\n"
        f"# {name}\n\nBody for {name}.\n"
    )


def test_skills_routes_require_auth(client, api_key, skills_root):
    assert client.get("/skills").status_code == 401
    assert client.get("/skills/demo").status_code == 401
    assert client.get("/skills/demo/download").status_code == 401
    assert client.post(
        "/skills",
        json={"name": "demo", "files": {"SKILL.md": _skill_md("demo")}},
    ).status_code == 401
    assert client.delete("/skills/demo").status_code == 401


def test_skills_crud_and_download(client, auth_headers, skills_root):
    name = "demo-skill"
    body = {
        "name": name,
        "files": {
            "SKILL.md": _skill_md(name, "Demo description"),
            "reference.md": "# Ref\n",
        },
    }
    created = client.post("/skills", headers=auth_headers, json=body)
    assert created.status_code == 200, created.text
    payload = created.json()
    assert payload["name"] == name
    assert payload["description"] == "Demo description"
    assert "SKILL.md" in payload["files"]
    assert payload["files"]["reference.md"] == "# Ref\n"

    listed = client.get("/skills", headers=auth_headers)
    assert listed.status_code == 200
    names = [item["name"] for item in listed.json()]
    assert name in names

    fetched = client.get(f"/skills/{name}", headers=auth_headers)
    assert fetched.status_code == 200
    assert fetched.json()["files"]["SKILL.md"].startswith("---")

    download = client.get(f"/skills/{name}/download", headers=auth_headers)
    assert download.status_code == 200
    assert download.headers["content-type"].startswith("application/zip")
    with zipfile.ZipFile(io.BytesIO(download.content)) as zf:
        names_in_zip = set(zf.namelist())
    assert f"{name}/SKILL.md" in names_in_zip
    assert f"{name}/reference.md" in names_in_zip

    # Upsert replaces files.
    updated = client.post(
        "/skills",
        headers=auth_headers,
        json={
            "name": name,
            "files": {"SKILL.md": _skill_md(name, "Updated")},
        },
    )
    assert updated.status_code == 200
    assert updated.json()["description"] == "Updated"
    assert "reference.md" not in updated.json()["files"]

    deleted = client.delete(f"/skills/{name}", headers=auth_headers)
    assert deleted.status_code == 200
    assert deleted.json() == {"status": "deleted", "name": name}
    assert client.get(f"/skills/{name}", headers=auth_headers).status_code == 404


def test_skills_not_found(client, auth_headers, skills_root):
    assert client.get("/skills/missing-skill", headers=auth_headers).status_code == 404
    assert (
        client.get("/skills/missing-skill/download", headers=auth_headers).status_code
        == 404
    )
    assert client.delete("/skills/missing-skill", headers=auth_headers).status_code == 404


def test_skills_validation_errors(client, auth_headers, skills_root):
    # Missing SKILL.md
    resp = client.post(
        "/skills",
        headers=auth_headers,
        json={"name": "bad-skill", "files": {"notes.md": "x"}},
    )
    assert resp.status_code == 400
    assert "SKILL.md" in resp.json()["detail"]

    # Path traversal
    resp = client.post(
        "/skills",
        headers=auth_headers,
        json={
            "name": "bad-skill",
            "files": {
                "SKILL.md": _skill_md("bad-skill"),
                "../escape.md": "nope",
            },
        },
    )
    assert resp.status_code == 400

    # Absolute path
    resp = client.post(
        "/skills",
        headers=auth_headers,
        json={
            "name": "bad-skill",
            "files": {
                "SKILL.md": _skill_md("bad-skill"),
                "/etc/passwd": "nope",
            },
        },
    )
    assert resp.status_code == 400

    # Frontmatter name mismatch
    resp = client.post(
        "/skills",
        headers=auth_headers,
        json={
            "name": "bad-skill",
            "files": {"SKILL.md": _skill_md("other-name")},
        },
    )
    assert resp.status_code == 400
    assert "must match" in resp.json()["detail"]

    # Invalid skill name
    resp = client.post(
        "/skills",
        headers=auth_headers,
        json={
            "name": "Bad_Name",
            "files": {"SKILL.md": "---\nname: Bad_Name\n---\n"},
        },
    )
    assert resp.status_code == 400


def test_skills_size_caps(client, auth_headers, skills_root):
    big = "x" * (256 * 1024 + 1)
    resp = client.post(
        "/skills",
        headers=auth_headers,
        json={
            "name": "too-big",
            "files": {"SKILL.md": _skill_md("too-big"), "big.txt": big},
        },
    )
    assert resp.status_code == 400

    files = {"SKILL.md": _skill_md("many-files")}
    for i in range(20):
        files[f"extra-{i}.md"] = "x"
    resp = client.post(
        "/skills",
        headers=auth_headers,
        json={"name": "many-files", "files": files},
    )
    assert resp.status_code == 400


def test_skills_root_missing_returns_503(client, auth_headers, monkeypatch):
    monkeypatch.delenv("SKILLS_ROOT", raising=False)
    clear_skills_store_cache()
    try:
        resp = client.get("/skills", headers=auth_headers)
        assert resp.status_code == 503
    finally:
        clear_skills_store_cache()


def test_skills_nested_companion_and_total_size(client, auth_headers, skills_root):
    name = "nested-skill"
    resp = client.post(
        "/skills",
        headers=auth_headers,
        json={
            "name": name,
            "files": {
                "SKILL.md": _skill_md(name),
                "scripts/helper.sh": "#!/bin/sh\necho hi\n",
            },
        },
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["files"]["scripts/helper.sh"].startswith("#!/bin/sh")
    assert (skills_root / name / "scripts" / "helper.sh").is_file()

    # Total size cap (1 MiB): several files under per-file limit but over total.
    chunk = "y" * (220 * 1024)
    files = {"SKILL.md": _skill_md("over-total")}
    for i in range(5):
        files[f"part-{i}.txt"] = chunk
    resp = client.post(
        "/skills",
        headers=auth_headers,
        json={"name": "over-total", "files": files},
    )
    assert resp.status_code == 400
    assert "total" in resp.json()["detail"].lower()


def test_parse_skill_frontmatter_variants():
    from src.ai.skills.frontmatter import parse_skill_frontmatter

    assert parse_skill_frontmatter("# no frontmatter\n") == (None, None)
    assert parse_skill_frontmatter("---\nname: x\n") == (None, None)

    name, desc = parse_skill_frontmatter(
        '---\nname: "quoted"\ndescription: plain desc\n---\n\nBody\n'
    )
    assert name == "quoted"
    assert desc == "plain desc"

    folded = (
        "---\nname: folded\ndescription: >-\n  Use this skill when\n"
        "  doing folded things.\n---\n\n# Folded\n"
    )
    name, desc = parse_skill_frontmatter(folded)
    assert name == "folded"
    assert desc is not None
    assert "Use this skill when" in desc
    assert "doing folded things" in desc


def test_list_skips_incomplete_skill_dirs(client, auth_headers, skills_root):
    orphan = skills_root / "orphan-dir"
    orphan.mkdir()
    (orphan / "notes.md").write_text("no skill md", encoding="utf-8")

    name = "real-skill"
    assert (
        client.post(
            "/skills",
            headers=auth_headers,
            json={"name": name, "files": {"SKILL.md": _skill_md(name)}},
        ).status_code
        == 200
    )
    names = [item["name"] for item in client.get("/skills", headers=auth_headers).json()]
    assert names == [name]


def test_skills_docs_and_compose_contract():
    """Docs/skills and compose stay aligned with the live /skills surface."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    skill = (root / ".agents" / "skills" / "dapp-skills" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    for path in (
        "/skills",
        "/skills/{name}",
        "/skills/{name}/download",
        "SKILLS_ROOT",
        "SKILLS_BACKEND",
        "dapp_skills",
        "LocalSkillsStore",
        "S3SkillsStore",
    ):
        assert path in skill, path

    auth = (root / ".agents" / "skills" / "dapp-api-auth" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "/skills" in auth
    assert "/lake" in auth

    data_plane = (root / ".agents" / "skills" / "dapp-data-plane" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "dapp_skills" in data_plane or "SKILLS_ROOT" in data_plane
    assert "private lake" in data_plane.lower() or "dapp-private-lake" in data_plane

    private_lake = (
        root / ".agents" / "skills" / "dapp-private-lake" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "LAKE_S3_" in private_lake
    assert "warehouse/" in private_lake
    assert "hermes/" in private_lake

    agents = (root / "AGENTS.md").read_text(encoding="utf-8")
    assert "dapp-skills" in agents
    assert "dapp-private-lake" in agents

    readme = (root / "README.md").read_text(encoding="utf-8")
    assert "/skills" in readme
    assert "SKILLS_BACKEND" in readme

    for compose_name in ("docker-compose.yml", "docker-compose.production.yml"):
        compose = (root / compose_name).read_text(encoding="utf-8")
        assert "dapp_skills" in compose
        assert "SKILLS_ROOT" in compose
        assert "SKILLS_BACKEND" in compose
        assert "/data/skills" in compose

    env_example = (root / ".env.example").read_text(encoding="utf-8")
    assert "SKILLS_ROOT" in env_example
    assert "SKILLS_BACKEND" in env_example
    prod_example = (root / ".env.production.example").read_text(encoding="utf-8")
    assert "SKILLS_ROOT" in prod_example

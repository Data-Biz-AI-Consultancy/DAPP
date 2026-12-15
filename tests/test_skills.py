"""File-based /skills routes."""

from __future__ import annotations

import io
import zipfile
from unittest.mock import MagicMock, patch

import pytest

from src.ai.memory.embeddings import EMBEDDING_DIM
from src.ai.skills.factory import clear_skills_store_cache


@pytest.fixture
def skills_root(tmp_path, monkeypatch):
    root = tmp_path / "skills"
    root.mkdir()
    monkeypatch.setenv("SKILLS_ROOT", str(root))
    clear_skills_store_cache()
    yield root
    clear_skills_store_cache()


@pytest.fixture(autouse=True)
def stub_skill_index_sync(monkeypatch):
    """Avoid VectorDB / embedder on CRUD paths unless a test patches explicitly."""
    monkeypatch.setattr(
        "src.api.routes.skills.upsert_skill_embedding",
        lambda *args, **kwargs: None,
    )
    monkeypatch.setattr(
        "src.api.routes.skills.delete_skill_embedding",
        lambda *args, **kwargs: None,
    )


def _skill_md(name: str, description: str = "A test skill") -> str:
    return (
        f"---\nname: {name}\ndescription: {description}\n---\n\n"
        f"# {name}\n\nBody for {name}.\n"
    )


def test_skills_routes_require_auth(client, api_key, skills_root):
    assert client.get("/skills").status_code == 401
    assert client.get("/skills/search", params={"query": "x"}).status_code == 401
    assert client.post("/skills/reindex").status_code == 401
    assert client.get("/skills/download", params={"all": "true"}).status_code == 401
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


def test_skills_download_all_requires_all_true(client, auth_headers, skills_root):
    missing = client.get("/skills/download", headers=auth_headers)
    assert missing.status_code == 400
    assert "/skills/{name}/download" in missing.json()["detail"]

    falsey = client.get(
        "/skills/download",
        headers=auth_headers,
        params={"all": "false"},
    )
    assert falsey.status_code == 400
    assert "/skills/{name}/download" in falsey.json()["detail"]


def test_skills_download_all_zip(client, auth_headers, skills_root):
    empty = client.get(
        "/skills/download",
        headers=auth_headers,
        params={"all": "true"},
    )
    assert empty.status_code == 200
    assert empty.headers["content-type"].startswith("application/zip")
    assert 'filename="skills.zip"' in empty.headers["content-disposition"]
    with zipfile.ZipFile(io.BytesIO(empty.content)) as zf:
        assert zf.namelist() == []

    for name in ("alpha-skill", "beta-skill"):
        resp = client.post(
            "/skills",
            headers=auth_headers,
            json={
                "name": name,
                "files": {
                    "SKILL.md": _skill_md(name),
                    "notes.md": f"# {name}\n",
                },
            },
        )
        assert resp.status_code == 200, resp.text

    download = client.get(
        "/skills/download",
        headers=auth_headers,
        params={"all": "true"},
    )
    assert download.status_code == 200
    assert download.headers["content-type"].startswith("application/zip")
    assert 'filename="skills.zip"' in download.headers["content-disposition"]
    with zipfile.ZipFile(io.BytesIO(download.content)) as zf:
        names_in_zip = set(zf.namelist())
    assert "alpha-skill/SKILL.md" in names_in_zip
    assert "alpha-skill/notes.md" in names_in_zip
    assert "beta-skill/SKILL.md" in names_in_zip
    assert "beta-skill/notes.md" in names_in_zip


def test_skills_download_not_captured_as_skill_name(client, auth_headers, skills_root):
    """GET /skills/download must not be routed as GET /skills/{name} with name=download."""
    response = client.get(
        "/skills/download",
        headers=auth_headers,
        params={"all": "true"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/zip")
    # Contrast: a missing skill name still 404s.
    assert client.get("/skills/download-me", headers=auth_headers).status_code == 404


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


def _fake_vector(seed: float = 0.01) -> list[float]:
    return [seed] * EMBEDDING_DIM


def test_skills_search_returns_hits(client, auth_headers, skills_root):
    hits = [
        {
            "name": "demo-skill",
            "description": "Demo description",
            "score": 0.87,
        }
    ]
    with patch(
        "src.api.routes.skills.search_skills",
        return_value={"status": "success", "query": "demo", "results": hits},
    ) as mocked:
        response = client.get(
            "/skills/search",
            headers=auth_headers,
            params={"query": "demo", "limit": 3},
        )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "success"
    assert body["query"] == "demo"
    assert body["results"][0]["name"] == "demo-skill"
    assert body["results"][0]["score"] == 0.87
    assert "files" not in body["results"][0]
    mocked.assert_called_once_with("demo", 3)


def test_skills_search_not_captured_as_skill_name(client, auth_headers, skills_root):
    """GET /skills/search must not be routed as GET /skills/{name} with name=search."""
    with patch(
        "src.api.routes.skills.search_skills",
        return_value={"status": "success", "query": "x", "results": []},
    ):
        response = client.get(
            "/skills/search",
            headers=auth_headers,
            params={"query": "x"},
        )
    assert response.status_code == 200
    assert response.json()["results"] == []
    # Contrast: a missing skill name still 404s.
    assert client.get("/skills/search-me", headers=auth_headers).status_code == 404


def test_skills_upsert_delete_updates_index(client, auth_headers, skills_root, monkeypatch):
    upsert_calls: list[tuple[str, dict[str, str]]] = []
    delete_calls: list[str] = []

    def capture_upsert(name: str, files: dict[str, str]) -> None:
        upsert_calls.append((name, files))

    def capture_delete(name: str) -> None:
        delete_calls.append(name)

    monkeypatch.setattr("src.api.routes.skills.upsert_skill_embedding", capture_upsert)
    monkeypatch.setattr("src.api.routes.skills.delete_skill_embedding", capture_delete)

    name = "indexed-skill"
    body = {"name": name, "files": {"SKILL.md": _skill_md(name, "Indexed")}}
    assert client.post("/skills", headers=auth_headers, json=body).status_code == 200
    assert len(upsert_calls) == 1
    assert upsert_calls[0][0] == name
    assert "SKILL.md" in upsert_calls[0][1]

    assert client.delete(f"/skills/{name}", headers=auth_headers).status_code == 200
    assert delete_calls == [name]


def test_skills_reindex_rebuilds_from_store(client, auth_headers, skills_root):
    with patch(
        "src.api.routes.skills.reindex_skills",
        return_value={"status": "success", "indexed": 2, "removed": 1},
    ) as mocked:
        response = client.post("/skills/reindex", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == {"status": "success", "indexed": 2, "removed": 1}
    mocked.assert_called_once()


def test_build_index_text_truncates_body():
    from src.ai.skills.index import _BODY_CAP, build_index_text

    name = "long-skill"
    body = "x" * (_BODY_CAP + 500)
    skill_md = f"---\nname: {name}\ndescription: Short desc\n---\n\n{body}\n"
    text, description = build_index_text(name, skill_md)
    assert description == "Short desc"
    assert text.startswith(name)
    assert "Short desc" in text
    assert len(text) < len(name) + len("Short desc") + _BODY_CAP + 50
    assert "x" * _BODY_CAP in text
    assert "x" * (_BODY_CAP + 1) not in text


def test_search_skills_uses_cosine_score(monkeypatch):
    from src.ai.skills import search as skill_search

    fake_vec = _fake_vector(0.02)
    monkeypatch.setattr(skill_search, "encode_texts", lambda texts: [fake_vec])

    row = {
        "name": "demo-skill",
        "metadata": {"description": "A test skill"},
        "score": 0.75,
    }
    conn = MagicMock()
    conn.execute.return_value.mappings.return_value = [row]
    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value = conn
    engine.connect.return_value.__exit__.return_value = None
    monkeypatch.setattr(skill_search, "get_vector_db_engine", lambda: engine)

    payload = skill_search.search_skills("find demo", limit=5)
    assert payload["status"] == "success"
    assert payload["query"] == "find demo"
    assert payload["results"] == [
        {"name": "demo-skill", "description": "A test skill", "score": 0.75}
    ]
    sql = str(conn.execute.call_args[0][0])
    assert "embeddings.skills" in sql
    assert "<=>" in sql
    assert "1 -" in sql


def test_upsert_skill_embedding_writes_row(monkeypatch):
    from src.ai.skills import index as skill_index

    fake_vec = _fake_vector(0.03)
    monkeypatch.setattr(skill_index, "encode_texts", lambda texts: [fake_vec])

    conn = MagicMock()
    engine = MagicMock()
    engine.begin.return_value.__enter__.return_value = conn
    engine.begin.return_value.__exit__.return_value = None
    monkeypatch.setattr(skill_index, "get_vector_db_engine", lambda: engine)

    skill_index.upsert_skill_embedding(
        "demo-skill",
        {"SKILL.md": _skill_md("demo-skill", "Demo description")},
    )
    assert conn.execute.called
    params = conn.execute.call_args[0][1]
    assert params["name"] == "demo-skill"
    assert "Demo description" in params["content"]
    assert "demo-skill" in params["content"]
    sql = str(conn.execute.call_args[0][0])
    assert "embeddings.skills" in sql
    assert "ON CONFLICT" in sql


def test_delete_skill_embedding_removes_row(monkeypatch):
    from src.ai.skills import index as skill_index

    conn = MagicMock()
    engine = MagicMock()
    engine.begin.return_value.__enter__.return_value = conn
    engine.begin.return_value.__exit__.return_value = None
    monkeypatch.setattr(skill_index, "get_vector_db_engine", lambda: engine)

    skill_index.delete_skill_embedding("demo-skill")
    params = conn.execute.call_args[0][1]
    assert params == {"name": "demo-skill"}
    sql = str(conn.execute.call_args[0][0])
    assert "DELETE FROM embeddings.skills" in sql


def test_reindex_skills_upserts_and_removes_orphans(monkeypatch):
    from src.ai.skills import index as skill_index

    store = MagicMock()
    store.list.return_value = [
        {"name": "keep-a"},
        {"name": "keep-b"},
    ]
    store.get.side_effect = lambda name: {
        "name": name,
        "files": {"SKILL.md": _skill_md(name)},
    }

    upserts: list[str] = []
    monkeypatch.setattr(
        skill_index,
        "upsert_skill_embedding",
        lambda name, files: upserts.append(name),
    )

    conn = MagicMock()
    conn.execute.return_value.rowcount = 3
    engine = MagicMock()
    engine.begin.return_value.__enter__.return_value = conn
    engine.begin.return_value.__exit__.return_value = None
    monkeypatch.setattr(skill_index, "get_vector_db_engine", lambda: engine)

    result = skill_index.reindex_skills(store)
    assert result == {"status": "success", "indexed": 2, "removed": 3}
    assert upserts == ["keep-a", "keep-b"]
    params = conn.execute.call_args[0][1]
    assert params["keep"] == ["keep-a", "keep-b"]


def test_reindex_skills_clears_index_when_store_empty(monkeypatch):
    from src.ai.skills import index as skill_index

    store = MagicMock()
    store.list.return_value = []

    conn = MagicMock()
    conn.execute.return_value.rowcount = 4
    engine = MagicMock()
    engine.begin.return_value.__enter__.return_value = conn
    engine.begin.return_value.__exit__.return_value = None
    monkeypatch.setattr(skill_index, "get_vector_db_engine", lambda: engine)

    result = skill_index.reindex_skills(store)
    assert result == {"status": "success", "indexed": 0, "removed": 4}
    sql = str(conn.execute.call_args[0][0])
    assert "DELETE FROM embeddings.skills" in sql
    assert "NOT IN" not in sql


def test_search_skills_rejects_empty_query():
    from src.ai.skills import search as skill_search
    from src.ai.skills.errors import SkillsStoreError

    with pytest.raises(SkillsStoreError, match="empty"):
        skill_search.search_skills("   ")


def test_search_skills_clamps_limit(monkeypatch):
    from src.ai.skills import search as skill_search

    fake_vec = _fake_vector(0.04)
    monkeypatch.setattr(skill_search, "encode_texts", lambda texts: [fake_vec])

    conn = MagicMock()
    conn.execute.return_value.mappings.return_value = []
    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value = conn
    engine.connect.return_value.__exit__.return_value = None
    monkeypatch.setattr(skill_search, "get_vector_db_engine", lambda: engine)

    skill_search.search_skills("q", limit=999)
    assert conn.execute.call_args[0][1]["limit"] == 50

    skill_search.search_skills("q", limit=0)
    assert conn.execute.call_args[0][1]["limit"] == 1

    skill_search.search_skills("q", limit="bad")  # type: ignore[arg-type]
    assert conn.execute.call_args[0][1]["limit"] == 8


def test_skills_docs_and_compose_contract():
    """Docs/skills and compose stay aligned with the live /skills surface."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    skill = (root / ".agents" / "skills" / "dapp-skills" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    for path in (
        "/skills",
        "/skills/search",
        "/skills/reindex",
        "/skills/download",
        "/skills/{name}",
        "/skills/{name}/download",
        "embeddings.skills",
        "SKILLS_ROOT",
        "SKILLS_BACKEND",
        "dapp_skills",
        "LocalSkillsStore",
        "S3SkillsStore",
        # Live S3 skills nest under Hermes — not a top-level lake zone.
        "hermes/{HERMES_INSTANCE_ID}/skills/{name}/",
        "Hermes subset",
    ):
        assert path in skill, path
    assert "top-level lake zone" in skill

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
    assert "hermes/{instance}/skills/{name}/" in data_plane

    private_lake = (
        root / ".agents" / "skills" / "dapp-private-lake" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "LAKE_S3_" in private_lake
    assert "warehouse/" in private_lake
    assert "hermes/" in private_lake
    assert "SeaweedFS" in private_lake
    assert "dapp-seaweed" in private_lake
    assert "dapp_seaweed_data" in private_lake
    assert "hermes/{HERMES_INSTANCE_ID}/skills/{name}/" in private_lake
    assert "Hermes subset" in private_lake
    assert "sibling top-level zone" in private_lake

    agents = (root / "AGENTS.md").read_text(encoding="utf-8")
    assert "dapp-skills" in agents
    assert "dapp-private-lake" in agents
    assert "SeaweedFS" in agents

    readme = (root / "README.md").read_text(encoding="utf-8")
    assert "/skills" in readme
    assert "SKILLS_BACKEND" in readme
    assert "SeaweedFS" in readme or "dapp-seaweed" in readme
    assert "hermes/{HERMES_INSTANCE_ID}/skills/{name}/" in readme
    assert "Hermes subset" in readme or "not a top-level zone" in readme

    assert "SeaweedFS" in data_plane

    for compose_name in ("docker-compose.yml", "docker-compose.production.yml"):
        compose = (root / compose_name).read_text(encoding="utf-8")
        assert "dapp_skills" in compose
        assert "SKILLS_ROOT" in compose
        assert "SKILLS_BACKEND" in compose
        assert "/data/skills" in compose
        # SeaweedFS cutover: in-stack lake is dapp-seaweed, not MinIO.
        assert "dapp-seaweed" in compose, compose_name
        assert "dapp_seaweed_data" in compose, compose_name
        assert "chrislusf/seaweedfs" in compose, compose_name
        assert "http://dapp-seaweed:9000" in compose, compose_name
        assert "dapp-minio" not in compose, compose_name
        assert "dapp-minio-init" not in compose, compose_name
        assert "dapp_minio_data" not in compose, compose_name
        assert "MINIO_ROOT_" not in compose, compose_name
        # Boot-decoupled: dapp-api must not depends_on the lake container
        # (local dapp-duckdb-ui may soft-depend on seaweed; API env may still
        # reference http://dapp-seaweed:9000).
        import re

        api_match = re.search(
            r"(?ms)^  dapp-api:\n(.*?)(?=^  [a-z0-9-]+:|\Z)",
            compose,
        )
        assert api_match, f"dapp-api service missing in {compose_name}"
        assert (
            re.search(
                r"(?ms)^\s+depends_on:\n(?:.*\n)*?\s+dapp-seaweed\s*:",
                api_match.group(1),
            )
            is None
        ), compose_name

    env_example = (root / ".env.example").read_text(encoding="utf-8")
    assert "SKILLS_ROOT" in env_example
    assert "SKILLS_BACKEND" in env_example
    assert "http://dapp-seaweed:9000" in env_example
    assert "SeaweedFS" in env_example or "dapp-seaweed" in env_example
    assert "hermes/{HERMES_INSTANCE_ID}/skills/{name}/" in env_example
    assert "not a top-level skills/ zone" in env_example
    prod_example = (root / ".env.production.example").read_text(encoding="utf-8")
    assert "SKILLS_ROOT" in prod_example
    assert "http://dapp-seaweed:9000" in prod_example
    assert "HERMES_INSTANCE_ID" in prod_example
    assert "hermes/{id}/skills/" in prod_example or "hermes/{HERMES_INSTANCE_ID}/skills/" in prod_example

    lake_s3_mod = (root / "src" / "utils" / "lake_s3.py").read_text(encoding="utf-8")
    assert "SeaweedFS" in lake_s3_mod
    assert "not a top-level skills/ zone" in lake_s3_mod
    assert "PREFIX_SKILLS" not in lake_s3_mod
    assert 'HERMES_KINDS = frozenset({"backups", "memories", "skills"})' in lake_s3_mod

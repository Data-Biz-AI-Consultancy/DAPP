"""Liveness / readiness."""


def test_healthz(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "dapp"


def test_openapi_registers_lake_hermes_and_config_routes(client):
    """Lake-first routers must appear in the published OpenAPI schema."""
    schema = client.get("/openapi.json").json()
    paths = schema["paths"]
    assert "/lake/hermes/snapshot" not in paths
    assert "/backup" in paths
    assert "/backup/create" not in paths
    assert "/lake/backups" not in paths
    assert "/config/soul" in paths
    assert "/memory/export" in paths
    assert "/state/export" in paths
    assert "/skills/download" in paths
    assert "/lake/objects" in paths
    # POST multipart /lake/objects retired — PUT only.
    assert "post" not in (paths.get("/lake/objects") or {})
    assert "put" in (paths.get("/lake/objects") or {})
    tag_names = {t["name"] for t in schema.get("tags", [])}
    assert tag_names == {"OLAP", "Lake", "AI", "health"}
    assert "Lake & OLAP" not in tag_names
    assert "memory" not in tag_names
    assert "skills" not in tag_names
    assert "state" not in tag_names
    assert "config" not in tag_names
    assert "Data Ingestion" not in tag_names
    assert "Data Transformation" not in tag_names
    assert "export" not in tag_names
    assert "lake" not in tag_names
    assert "backup" not in tag_names
    # Four ownership tags by path prefix.
    assert "/run/offload" in paths
    assert "/run/export" not in paths
    assert (paths["/run/ingest"]["post"].get("tags") or []) == ["OLAP"]
    assert (paths["/run/transform"]["post"].get("tags") or []) == ["OLAP"]
    assert (paths["/run/offload"]["post"].get("tags") or []) == ["OLAP"]
    # Park upload is /backup (AI); lake objects stay Lake.
    assert (paths["/backup"]["post"].get("tags") or []) == ["AI"]
    assert (paths["/backup"]["get"].get("tags") or []) == ["AI"]
    assert (paths["/lake/objects"]["put"].get("tags") or []) == ["Lake"]
    assert (paths["/lake/health"]["get"].get("tags") or []) == ["Lake"]
    assert (paths["/config/soul"]["get"].get("tags") or []) == ["AI"]
    assert (paths["/config/soul"]["put"].get("tags") or []) == ["AI"]
    assert (paths["/memory/export"]["get"].get("tags") or []) == ["AI"]
    assert (paths["/skills/download"]["get"].get("tags") or []) == ["AI"]
    assert (paths["/state/export"]["get"].get("tags") or []) == ["AI"]
    assert (paths["/healthz"]["get"].get("tags") or []) == ["health"]
    assert (paths["/readyz"]["get"].get("tags") or []) == ["health"]


def test_readyz_without_lake(client, monkeypatch):
    monkeypatch.delenv("LAKE_S3_ENDPOINT", raising=False)
    monkeypatch.delenv("LAKE_S3_ACCESS_KEY", raising=False)
    monkeypatch.delenv("LAKE_S3_SECRET_KEY", raising=False)
    monkeypatch.delenv("LAKE_S3_BUCKET", raising=False)
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"


def test_readyz_with_lake_configured(client, monkeypatch):
    monkeypatch.setenv("LAKE_S3_ENDPOINT", "http://localhost:9000")
    monkeypatch.setenv("LAKE_S3_ACCESS_KEY", "test-access")
    monkeypatch.setenv("LAKE_S3_SECRET_KEY", "test-secret")
    monkeypatch.setenv("LAKE_S3_BUCKET", "dapp-private")
    from src.utils.lake_s3 import clear_lake_s3_cache

    clear_lake_s3_cache()
    response = client.get("/readyz")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["lake"] == "configured"
    assert body["bucket"] == "dapp-private"
    clear_lake_s3_cache()


def test_lake_first_docs_contract():
    """README / AGENTS / skills stay aligned with lake-first ownership."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    readme = (root / "README.md").read_text(encoding="utf-8")
    agents = (root / "AGENTS.md").read_text(encoding="utf-8")
    for text in (readme, agents):
        assert "OpenAPI tags" in text or "**OLAP**" in text
        assert "/run/offload" in text or "`/run/*`" in text
        assert "POST|GET /backup" in text or "`/backup`" in text
        assert "hermes/{instance}" in text or "hermes/{instance_id}" in text

    assert "raw/olap-offload" in readme
    assert "/lake/backups" not in readme
    assert "/lake/hermes/snapshot" not in readme
    assert "/memory/embed" not in readme
    assert "/memory/distill" not in readme
    assert "/memory/episodic" not in readme

    lake_memory = (
        root / ".agents" / "skills" / "dapp-lake-memory" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "hermes_layout.py" in lake_memory
    assert "/memory/embed" in lake_memory  # documented as removed
    assert "removed" in lake_memory.lower()
    assert "cosine.py" in lake_memory

    olap = (
        root / ".agents" / "skills" / "dapp-motherduck-olap" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "POST /run/offload" in olap
    assert "raw/olap-offload/{ts}/" in olap

    private_lake = (
        root / ".agents" / "skills" / "dapp-private-lake" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "POST /backup" in private_lake
    assert "raw/olap-offload/{ts}/" in private_lake
    assert "no bundled snapshot" in private_lake.lower() or "snapshot" in private_lake

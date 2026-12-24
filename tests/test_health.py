"""Liveness / readiness."""


def test_healthz(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "dapp"


_HTTP_METHODS = frozenset({"get", "post", "put", "delete", "patch", "head", "options"})
_PUBLIC_PROBES = frozenset({("/healthz", "get"), ("/readyz", "get")})


def _iter_openapi_operations(paths: dict):
    """Yield (path, method, operation) for every HTTP operation in the schema."""
    for path, methods in sorted(paths.items()):
        if not isinstance(methods, dict):
            continue
        for method, op in methods.items():
            if method not in _HTTP_METHODS or not isinstance(op, dict):
                continue
            yield path, method, op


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


def test_openapi_operations_have_agent_oriented_docs(client):
    """Every published operation exposes non-empty summary + description for agents."""
    schema = client.get("/openapi.json").json()
    assert (schema.get("info") or {}).get("description", "").strip()

    tags_by_name = {t["name"]: t for t in schema.get("tags", [])}
    for name in ("OLAP", "Lake", "AI", "health"):
        desc = (tags_by_name.get(name) or {}).get("description") or ""
        assert desc.strip(), f"tag {name} missing description"
        assert any(
            needle in desc
            for needle in ("Auth", "API key", "X-API-Key", "no API key")
        ), f"tag {name} should mention auth"

    paths = schema["paths"]
    ops = list(_iter_openapi_operations(paths))
    assert ops, "OpenAPI paths must expose at least one operation"
    auth_ops = [(p, m, op) for p, m, op in ops if (p, m) not in _PUBLIC_PROBES]
    assert len(auth_ops) >= 20, (
        f"expected a full authenticated surface, got {len(auth_ops)} ops"
    )

    for path, method, op in ops:
        summary = (op.get("summary") or "").strip()
        description = (op.get("description") or "").strip()
        assert summary, f"{method.upper()} {path} missing summary"
        assert description, f"{method.upper()} {path} missing description"
        # Agent orientation: ownership / auth / when-to-use cues.
        lowered = description.lower()
        assert (
            "auth" in lowered
            or "api key" in lowered
            or "ownership" in lowered
            or (path, method) in _PUBLIC_PROBES
        ), f"{method.upper()} {path} description lacks auth/ownership context"


def test_readyz_without_lake(client, monkeypatch):
    monkeypatch.delenv("LAKE_S3_ENDPOINT", raising=False)
    monkeypatch.delenv("LAKE_S3_ACCESS_KEY", raising=False)
    monkeypatch.delenv("LAKE_S3_SECRET_KEY", raising=False)
    monkeypatch.delenv("LAKE_S3_BUCKET", raising=False)
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"


def test_readyz_postgres_ok_when_memories_ready(client, monkeypatch):
    monkeypatch.setenv("MEMORY_BACKEND", "postgres")
    monkeypatch.setenv("LAKE_S3_ENDPOINT", "http://localhost:9000")
    monkeypatch.setenv("LAKE_S3_ACCESS_KEY", "test-access")
    monkeypatch.setenv("LAKE_S3_SECRET_KEY", "test-secret")
    monkeypatch.setenv("LAKE_S3_BUCKET", "dapp-private")
    from src.utils.lake_s3 import clear_lake_s3_cache

    monkeypatch.setattr("src.ai.memory.health.memory_ready", lambda: (True, None))
    clear_lake_s3_cache()
    response = client.get("/readyz")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["memory"] == "pgvector"
    clear_lake_s3_cache()


def test_lifespan_bootstraps_postgres_schema(monkeypatch):
    called = {}

    def _ensure():
        called["ok"] = True

    monkeypatch.setenv("MEMORY_BACKEND", "postgres")
    monkeypatch.setattr("src.ai.vectordb.bootstrap.ensure_schema", _ensure)
    from fastapi.testclient import TestClient
    from src.api.main import app

    with TestClient(app):
        pass
    assert called["ok"] is True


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
    assert "/config/soul" in lake_memory
    assert "/state" in lake_memory

    vector_memory = (
        root / ".agents" / "skills" / "dapp-vector-memory" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "DATABASE_URL" in vector_memory
    assert "pgvector" in vector_memory.lower()
    assert "/memory/search" in vector_memory
    assert "/memory/embed" in vector_memory  # documented as removed
    assert "removed" in vector_memory.lower()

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

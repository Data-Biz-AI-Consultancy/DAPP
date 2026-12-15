"""S3 SkillsStore + factory backend selection (mocked lake_s3; no SeaweedFS required)."""

from __future__ import annotations

import io
import zipfile
from typing import Any, Optional

import pytest

from src.ai.skills.errors import SkillNotFoundError, SkillsStoreError
from src.ai.skills.factory import clear_skills_store_cache, get_skills_store
from src.ai.skills.s3 import S3SkillsStore


def _skill_md(name: str, description: str = "A test skill") -> str:
    return (
        f"---\nname: {name}\ndescription: {description}\n---\n\n"
        f"# {name}\n\nBody for {name}.\n"
    )


class FakeLake:
    """In-memory stand-in for ``src.utils.lake_s3`` helpers."""

    def __init__(self, instance_id: str = "default") -> None:
        self.objects: dict[str, bytes] = {}
        self._configured = True
        self._instance_id = instance_id

    def lake_configured(self) -> bool:
        return self._configured

    def skills_prefix(self, name: str = "", *extra: str) -> str:
        parts = ["hermes", self._instance_id, "skills"]
        if name:
            parts.append(name)
        parts.extend(p for p in extra if p)
        return "/".join(parts) + "/"

    def put_bytes(
        self,
        key: str,
        body: bytes,
        *,
        content_type: str = "application/octet-stream",
        metadata: Optional[dict[str, str]] = None,
    ) -> str:
        self.objects[key] = body
        return key

    def get_bytes(self, key: str) -> tuple[bytes, dict[str, Any]]:
        if key not in self.objects:
            raise KeyError(key)
        data = self.objects[key]
        return data, {"content_length": len(data)}

    def list_keys(
        self,
        prefix: str,
        *,
        max_keys: int = 1000,
        continuation_token: Optional[str] = None,
    ) -> dict[str, Any]:
        matching = sorted(k for k in self.objects if k.startswith(prefix))
        return {
            "objects": [{"key": k, "size": len(self.objects[k])} for k in matching],
            "prefix": prefix,
            "is_truncated": False,
            "next_continuation_token": None,
        }

    def delete_key(self, key: str) -> None:
        self.objects.pop(key, None)

    def head_key(self, key: str) -> Optional[dict[str, Any]]:
        if key not in self.objects:
            return None
        return {"key": key, "content_length": len(self.objects[key])}


@pytest.fixture
def fake_lake(monkeypatch) -> FakeLake:
    fake = FakeLake()
    monkeypatch.setattr("src.ai.skills.s3.lake_s3", fake)
    return fake


@pytest.fixture
def s3_store(fake_lake: FakeLake) -> S3SkillsStore:
    return S3SkillsStore()


def test_s3_skills_crud_and_companions(s3_store: S3SkillsStore, fake_lake: FakeLake):
    name = "demo-skill"
    created = s3_store.put(
        name,
        {
            "SKILL.md": _skill_md(name, "Demo description"),
            "SOUL.md": "# Soul\n",
            "DESIGN.md": "# Design\n",
            "scripts/helper.sh": "#!/bin/sh\n",
        },
    )
    assert created["description"] == "Demo description"
    assert created["files"]["SOUL.md"] == "# Soul\n"
    assert "hermes/default/skills/demo-skill/SKILL.md" in fake_lake.objects
    assert "hermes/default/skills/demo-skill/scripts/helper.sh" in fake_lake.objects

    listed = s3_store.list()
    assert any(item["name"] == name for item in listed)

    fetched = s3_store.get(name)
    assert fetched["files"]["DESIGN.md"] == "# Design\n"

    zipped = s3_store.zip_bytes(name)
    assert zipped[:2] == b"PK"

    all_zipped = s3_store.zip_all_bytes()
    assert all_zipped[:2] == b"PK"
    with zipfile.ZipFile(io.BytesIO(all_zipped)) as zf:
        names_in_zip = set(zf.namelist())
    assert f"{name}/SKILL.md" in names_in_zip
    assert f"{name}/scripts/helper.sh" in names_in_zip

    s3_store.delete(name)
    assert not any(
        k.startswith("hermes/default/skills/demo-skill/") for k in fake_lake.objects
    )
    with pytest.raises(SkillNotFoundError):
        s3_store.get(name)

    empty_zip = s3_store.zip_all_bytes()
    with zipfile.ZipFile(io.BytesIO(empty_zip)) as zf:
        assert zf.namelist() == []


def test_s3_skills_custom_hermes_instance(monkeypatch):
    fake = FakeLake(instance_id="la-passione")
    monkeypatch.setattr("src.ai.skills.s3.lake_s3", fake)
    store = S3SkillsStore()
    assert store.prefix == "hermes/la-passione/skills/"
    store.put("custom-skill", {"SKILL.md": _skill_md("custom-skill")})
    assert "hermes/la-passione/skills/custom-skill/SKILL.md" in fake.objects


def test_s3_skills_not_found(s3_store: S3SkillsStore):
    with pytest.raises(SkillNotFoundError):
        s3_store.get("missing-skill")
    with pytest.raises(SkillNotFoundError):
        s3_store.delete("missing-skill")


def test_factory_s3_backend(monkeypatch, fake_lake: FakeLake):
    monkeypatch.setenv("SKILLS_BACKEND", "s3")
    monkeypatch.setenv("LAKE_S3_ENDPOINT", "http://dapp-seaweed:9000")
    monkeypatch.setenv("LAKE_S3_ACCESS_KEY", "dappminio")
    monkeypatch.setenv("LAKE_S3_SECRET_KEY", "dappminio-secret")
    monkeypatch.setenv("LAKE_S3_BUCKET", "dapp-private")
    clear_skills_store_cache()
    try:
        store = get_skills_store()
        assert isinstance(store, S3SkillsStore)
        store.put("factory-skill", {"SKILL.md": _skill_md("factory-skill")})
        assert store.get("factory-skill")["name"] == "factory-skill"
    finally:
        clear_skills_store_cache()


def test_factory_s3_missing_env_raises(monkeypatch):
    monkeypatch.setenv("SKILLS_BACKEND", "s3")
    for key in (
        "LAKE_S3_ENDPOINT",
        "LAKE_S3_ACCESS_KEY",
        "LAKE_S3_SECRET_KEY",
        "LAKE_S3_BUCKET",
    ):
        monkeypatch.delenv(key, raising=False)
    clear_skills_store_cache()
    try:
        with pytest.raises(SkillsStoreError) as excinfo:
            get_skills_store()
        detail = str(excinfo.value).lower()
        assert (
            "misconfigured" in detail
            or "missing" in detail
            or "not configured" in detail
            or "requires lake_s3" in detail
        )
    finally:
        clear_skills_store_cache()


def test_factory_unknown_backend(monkeypatch):
    monkeypatch.setenv("SKILLS_BACKEND", "redis")
    clear_skills_store_cache()
    try:
        with pytest.raises(SkillsStoreError) as excinfo:
            get_skills_store()
        assert "Unknown SKILLS_BACKEND" in str(excinfo.value)
    finally:
        clear_skills_store_cache()


def test_factory_default_local(tmp_path, monkeypatch):
    root = tmp_path / "skills"
    root.mkdir()
    monkeypatch.setenv("SKILLS_BACKEND", "local")
    monkeypatch.setenv("SKILLS_ROOT", str(root))
    clear_skills_store_cache()
    try:
        from src.ai.skills.local import LocalSkillsStore

        store = get_skills_store()
        assert isinstance(store, LocalSkillsStore)
    finally:
        clear_skills_store_cache()


def test_skills_s3_misconfigured_returns_503(client, auth_headers, monkeypatch):
    monkeypatch.setenv("SKILLS_BACKEND", "s3")
    for key in (
        "LAKE_S3_ENDPOINT",
        "LAKE_S3_ACCESS_KEY",
        "LAKE_S3_SECRET_KEY",
        "LAKE_S3_BUCKET",
    ):
        monkeypatch.delenv(key, raising=False)
    clear_skills_store_cache()
    try:
        resp = client.get("/skills", headers=auth_headers)
        assert resp.status_code == 503
    finally:
        clear_skills_store_cache()

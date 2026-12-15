"""POST /backup/create — assemble export archive and upload kind=dapp."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from unittest.mock import patch

import pytest

from src.ai.backup.create import (
    MAX_ARCHIVE_BYTES,
    assemble_backup_archive,
    create_backup,
)
from src.ai.backup.errors import BackupNotConfiguredError, BackupValidationError
from src.ai.config.factory import clear_soul_store_cache
from src.ai.skills.factory import clear_skills_store_cache
from src.ai.state.factory import clear_agent_kv_store_cache
from src.lake.errors import LakeNotConfiguredError


@pytest.fixture
def backup_deps(monkeypatch, tmp_path):
    monkeypatch.setenv("CONFIG_SOUL_BACKEND", "memory")
    monkeypatch.setenv("STATE_KV_BACKEND", "memory")
    monkeypatch.setenv("SKILLS_BACKEND", "local")
    monkeypatch.setenv("SKILLS_ROOT", str(tmp_path / "skills"))
    (tmp_path / "skills").mkdir(parents=True, exist_ok=True)
    monkeypatch.delenv("HERMES_INSTANCE_ID", raising=False)
    monkeypatch.setattr(
        "src.api.routes.skills.upsert_skill_embedding",
        lambda *args, **kwargs: None,
    )
    monkeypatch.setattr(
        "src.api.routes.skills.delete_skill_embedding",
        lambda *args, **kwargs: None,
    )
    clear_soul_store_cache()
    clear_agent_kv_store_cache()
    clear_skills_store_cache()
    yield
    clear_soul_store_cache()
    clear_agent_kv_store_cache()
    clear_skills_store_cache()


def _seed_stores(client, auth_headers):
    soul = client.put(
        "/config/soul",
        headers=auth_headers,
        json={
            "system_prompt": "You are DAPP.",
            "persona": {"tone": "direct"},
        },
    )
    assert soul.status_code == 200, soul.text

    state = client.put(
        "/state/agent-a/scratch",
        headers=auth_headers,
        json={"value": {"note": 1}},
    )
    assert state.status_code == 200, state.text

    skill = client.post(
        "/skills",
        headers=auth_headers,
        json={
            "name": "backup-skill",
            "files": {
                "SKILL.md": (
                    "---\nname: backup-skill\ndescription: Backup test\n---\n\n# Backup\n"
                )
            },
        },
    )
    assert skill.status_code == 200, skill.text


def test_backup_create_requires_auth(client, api_key, backup_deps):
    assert client.post("/backup/create").status_code == 401


def test_backup_create_503_when_lake_misconfigured(
    client, auth_headers, backup_deps
):
    _seed_stores(client, auth_headers)

    memory_payload = {
        "facts": b'{"table":"facts","row":{"id":1}}\n',
        "events": b"",
        "staging": b"",
        "embeddings": b"",
    }

    with patch(
        "src.ai.backup.create._memory_table_bytes", return_value=memory_payload
    ), patch(
        "src.ai.backup.create.upload_backup",
        side_effect=LakeNotConfiguredError("Private lake S3 is not configured"),
    ):
        resp = client.post("/backup/create", headers=auth_headers)

    assert resp.status_code == 503
    assert "lake" in resp.json()["detail"].lower() or "configured" in resp.json()[
        "detail"
    ].lower()


def test_backup_create_uploads_and_returns_checksums(
    client, auth_headers, backup_deps
):
    _seed_stores(client, auth_headers)

    memory_payload = {
        "facts": b'{"table":"facts","row":{"id":1}}\n',
        "events": b'{"table":"events","row":{"id":2}}\n',
        "staging": b"",
        "embeddings": b'{"table":"embeddings","row":{"embedding":[0.1]}}\n',
    }

    uploaded: dict = {}

    def _fake_upload(**kwargs):
        uploaded.update(kwargs)
        return {
            "status": "stored",
            "instance_id": kwargs["instance_id"],
            "kind": kwargs["kind"],
            "timestamp": "20260515T120000Z",
            "prefix": f"hermes/{kwargs['instance_id']}/backups/20260515T120000Z/",
            "archive_key": (
                f"hermes/{kwargs['instance_id']}/backups/20260515T120000Z/"
                f"{kwargs['archive_filename']}"
            ),
            "manifest_key": (
                f"hermes/{kwargs['instance_id']}/backups/20260515T120000Z/"
                "manifest.json"
            ),
            "bytes": len(kwargs["archive"]),
        }

    with patch(
        "src.ai.backup.create._memory_table_bytes", return_value=memory_payload
    ), patch(
        "src.ai.backup.create.upload_backup", side_effect=_fake_upload
    ) as mocked:
        resp = client.post("/backup/create", headers=auth_headers)

    assert resp.status_code == 200, resp.text
    payload = resp.json()
    assert payload["kind"] == "dapp"
    assert payload["instance_id"] == "default"
    assert payload["prefix"].startswith("hermes/default/backups/")
    assert payload["archive_key"].endswith("dapp-backup.zip")
    assert payload["manifest_key"].endswith("manifest.json")
    assert "checksums" in payload
    assert set(payload["checksums"]) == {
        "memory/facts.jsonl",
        "memory/events.jsonl",
        "memory/staging.jsonl",
        "memory/embeddings.jsonl",
        "skills.zip",
    }
    for path, digest in payload["checksums"].items():
        assert len(digest) == 64
        int(digest, 16)

    mocked.assert_called_once()
    assert uploaded["kind"] == "dapp"
    assert uploaded["archive_filename"] == "dapp-backup.zip"
    assert uploaded["manifest"]["checksums"] == payload["checksums"]

    with zipfile.ZipFile(io.BytesIO(uploaded["archive"])) as zf:
        names = set(zf.namelist())
        assert "soul.json" in names
        assert "state/kv.jsonl" in names
        assert "skills.zip" in names
        assert "manifest.json" in names
        for alias in ("facts", "events", "staging", "embeddings"):
            assert f"memory/{alias}.jsonl" in names
        soul = json.loads(zf.read("soul.json"))
        assert soul["payload"]["system_prompt"] == "You are DAPP."
        state_lines = [
            ln for ln in zf.read("state/kv.jsonl").decode("utf-8").splitlines() if ln
        ]
        assert len(state_lines) == 1
        assert json.loads(state_lines[0])["namespace"] == "agent-a"
        assert zf.read("memory/facts.jsonl") == memory_payload["facts"]
        skills = zf.read("skills.zip")
        assert (
            hashlib.sha256(skills).hexdigest() == payload["checksums"]["skills.zip"]
        )
        assert (
            hashlib.sha256(memory_payload["facts"]).hexdigest()
            == payload["checksums"]["memory/facts.jsonl"]
        )


def test_backup_create_instance_id_query(client, auth_headers, backup_deps):
    client.put(
        "/config/soul",
        headers=auth_headers,
        params={"instance_id": "la-passione"},
        json={"system_prompt": "instance"},
    )

    def _fake_upload(**kwargs):
        return {
            "status": "stored",
            "instance_id": kwargs["instance_id"],
            "kind": "dapp",
            "timestamp": "20260515T120000Z",
            "prefix": f"hermes/{kwargs['instance_id']}/backups/20260515T120000Z/",
            "archive_key": (
                f"hermes/{kwargs['instance_id']}/backups/20260515T120000Z/"
                "dapp-backup.zip"
            ),
            "manifest_key": (
                f"hermes/{kwargs['instance_id']}/backups/20260515T120000Z/"
                "manifest.json"
            ),
            "bytes": len(kwargs["archive"]),
        }

    with patch(
        "src.ai.backup.create._memory_table_bytes",
        return_value={
            "facts": b"",
            "events": b"",
            "staging": b"",
            "embeddings": b"",
        },
    ), patch("src.ai.backup.create.upload_backup", side_effect=_fake_upload):
        resp = client.post(
            "/backup/create",
            headers=auth_headers,
            params={"instance_id": "la-passione"},
        )

    assert resp.status_code == 200, resp.text
    assert resp.json()["instance_id"] == "la-passione"
    assert resp.json()["prefix"].startswith("hermes/la-passione/backups/")


def test_assemble_backup_size_cap(monkeypatch, backup_deps):
    monkeypatch.setattr(
        "src.ai.backup.create.MAX_ARCHIVE_BYTES",
        200,
    )
    with patch(
        "src.ai.backup.create._soul_bytes",
        return_value=b"{}",
    ), patch(
        "src.ai.backup.create._memory_table_bytes",
        return_value={
            "facts": b"x" * 100,
            "events": b"y" * 100,
            "staging": b"",
            "embeddings": b"",
        },
    ), patch(
        "src.ai.backup.create._state_kv_bytes",
        return_value=b"",
    ), patch(
        "src.ai.backup.create._skills_zip_bytes",
        return_value=b"PK\x05\x06" + b"\x00" * 18,
    ):
        with pytest.raises(BackupValidationError, match="size cap"):
            assemble_backup_archive(instance_id="default")


def test_create_backup_maps_lake_not_configured(backup_deps):
    with patch(
        "src.ai.backup.create.assemble_backup_archive",
        return_value=(b"PK", {"checksums": {}, "kind": "dapp", "instance_id": "default"}),
    ), patch(
        "src.ai.backup.create.upload_backup",
        side_effect=LakeNotConfiguredError("no lake"),
    ):
        with pytest.raises(BackupNotConfiguredError):
            create_backup(instance_id="default")


def test_upload_backup_accepts_dapp_kind(monkeypatch):
    from src.lake import service as lake_service

    put_calls: list[tuple] = []

    monkeypatch.setattr(lake_service.lake_s3, "lake_configured", lambda: True)
    monkeypatch.setattr(
        lake_service.lake_s3,
        "hermes_prefix",
        lambda inst, zone, ts=None: (
            f"hermes/{inst}/{zone}/{ts}/" if ts else f"hermes/{inst}/{zone}/"
        ),
    )
    monkeypatch.setattr(
        lake_service,
        "_backup_ts",
        lambda: "20260515T120000Z",
    )

    def _put(key, body, content_type=None, metadata=None):
        put_calls.append((key, body, content_type, metadata))

    monkeypatch.setattr(lake_service.lake_s3, "put_bytes", _put)

    result = lake_service.upload_backup(
        instance_id="unit-1",
        archive=b"archive-bytes",
        kind="dapp",
        archive_filename="dapp-backup.zip",
        manifest={"checksums": {"skills.zip": "abc"}},
    )
    assert result["kind"] == "dapp"
    assert result["prefix"] == "hermes/unit-1/backups/20260515T120000Z/"
    assert result["archive_key"].endswith("dapp-backup.zip")
    assert len(put_calls) == 2
    assert put_calls[0][3]["kind"] == "dapp"


def test_backup_docs_contract():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    readme = (root / "README.md").read_text(encoding="utf-8")
    assert "/backup/create" in readme
    assert "OUT OF SCOPE" in readme or "out of scope" in readme.lower()

    auth = (root / ".agents" / "skills" / "dapp-api-auth" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "/backup" in auth

    lake = (
        root / ".agents" / "skills" / "dapp-private-lake" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "kind=dapp" in lake or "dapp" in lake

    assert MAX_ARCHIVE_BYTES == 512 * 1024 * 1024

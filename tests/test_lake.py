"""Private data lake /lake routes."""

from __future__ import annotations

import base64
import io
from unittest.mock import patch

import pytest

from src.utils.lake_s3 import clear_lake_s3_cache


@pytest.fixture
def lake_env(monkeypatch):
    monkeypatch.setenv("LAKE_S3_ENDPOINT", "http://localhost:9000")
    monkeypatch.setenv("LAKE_S3_ACCESS_KEY", "test-access")
    monkeypatch.setenv("LAKE_S3_SECRET_KEY", "test-secret")
    monkeypatch.setenv("LAKE_S3_BUCKET", "dapp-private")
    monkeypatch.setenv("LAKE_S3_REGION", "us-east-1")
    monkeypatch.setenv("LAKE_S3_PATH_STYLE", "true")
    monkeypatch.delenv("LAKEKEEPER_URL", raising=False)
    clear_lake_s3_cache()
    yield
    clear_lake_s3_cache()


def test_lake_routes_require_auth(client, api_key, lake_env):
    assert client.get("/lake/health").status_code == 401
    assert client.get("/backup").status_code == 401
    assert client.get("/lake/objects").status_code == 401
    assert client.post("/lake/query", json={"sql": "select 1"}).status_code == 401


def test_lake_health_not_configured(client, auth_headers, monkeypatch):
    monkeypatch.delenv("LAKE_S3_ENDPOINT", raising=False)
    monkeypatch.delenv("LAKE_S3_ACCESS_KEY", raising=False)
    monkeypatch.delenv("LAKE_S3_SECRET_KEY", raising=False)
    monkeypatch.delenv("LAKE_S3_BUCKET", raising=False)
    clear_lake_s3_cache()
    resp = client.get("/lake/health", headers=auth_headers)
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["status"] == "not_configured"
    assert payload["s3_configured"] is False


def test_lake_ops_return_503_when_s3_missing(client, auth_headers, monkeypatch):
    monkeypatch.delenv("LAKE_S3_ENDPOINT", raising=False)
    monkeypatch.delenv("LAKE_S3_ACCESS_KEY", raising=False)
    monkeypatch.delenv("LAKE_S3_SECRET_KEY", raising=False)
    monkeypatch.delenv("LAKE_S3_BUCKET", raising=False)
    clear_lake_s3_cache()

    assert client.get("/backup", headers=auth_headers).status_code == 503
    assert client.get("/lake/objects", headers=auth_headers).status_code == 503
    assert (
        client.post(
            "/lake/objects/json",
            headers=auth_headers,
            json={
                "key": "a.txt",
                "content_base64": base64.b64encode(b"x").decode("ascii"),
            },
        ).status_code
        == 503
    )
    assert (
        client.post(
            "/lake/query",
            headers=auth_headers,
            json={"sql": "select 1"},
        ).status_code
        == 503
    )


def test_backup_upload_and_list(client, auth_headers, lake_env):
    stored: dict[str, bytes] = {}

    def fake_put(key, body, *, content_type="application/octet-stream", metadata=None):
        stored[key] = body
        return key

    def fake_list(prefix, *, max_keys=1000, continuation_token=None, delimiter=None):
        objects = [
            {"key": k, "size": len(v), "etag": "abc", "last_modified": None}
            for k, v in stored.items()
            if k.startswith(prefix)
        ]
        return {
            "objects": objects,
            "prefix": prefix,
            "is_truncated": False,
            "next_continuation_token": None,
            "common_prefixes": [],
        }

    with (
        patch("src.lake.service.lake_s3.put_bytes", side_effect=fake_put),
        patch("src.lake.service.lake_s3.list_keys", side_effect=fake_list),
    ):
        upload = client.post(
            "/backup",
            headers=auth_headers,
            data={
                "instance_id": "hermes-1",
                "kind": "hermes",
                "manifest": '{"note":"n1"}',
            },
            files={
                "archive": (
                    "opt-data.tar.zst",
                    io.BytesIO(b"fake-archive"),
                    "application/octet-stream",
                )
            },
        )
        assert upload.status_code == 200, upload.text
        payload = upload.json()
        assert payload["status"] == "stored"
        assert payload["instance_id"] == "hermes-1"
        assert payload["kind"] == "hermes"
        assert payload["prefix"].startswith("hermes/hermes-1/backups/")
        assert payload["archive_key"].endswith("opt-data.tar.zst")
        assert any(k.endswith("manifest.json") for k in stored)

        listed = client.get(
            "/backup",
            headers=auth_headers,
            params={"instance_id": "hermes-1"},
        )
        assert listed.status_code == 200
        backups = listed.json()["backups"]
        assert len(backups) == 1
        assert backups[0]["instance_id"] == "hermes-1"
        assert backups[0]["prefix"] == payload["prefix"]


def test_objects_put_list_get(client, auth_headers, lake_env):
    stored: dict[str, tuple[bytes, str | None]] = {}

    def fake_put(key, body, *, content_type="application/octet-stream", metadata=None):
        stored[key] = (body, content_type)
        return key

    def fake_list(prefix, *, max_keys=1000, continuation_token=None, delimiter=None):
        objects = [
            {"key": k, "size": len(v[0]), "etag": "etag-1", "last_modified": None}
            for k, v in stored.items()
            if k.startswith(prefix)
        ]
        return {
            "objects": objects,
            "prefix": prefix,
            "is_truncated": False,
            "next_continuation_token": None,
            "common_prefixes": [],
        }

    def fake_get(key):
        if key not in stored:
            from src.utils.lake_s3 import LakeObjectNotFoundError

            raise LakeObjectNotFoundError(key)
        body, content_type = stored[key]
        return body, {
            "key": key,
            "content_type": content_type,
            "content_length": len(body),
            "etag": "etag-1",
            "last_modified": None,
            "metadata": {},
        }

    with (
        patch("src.lake.service.lake_s3.put_bytes", side_effect=fake_put),
        patch("src.lake.service.lake_s3.list_keys", side_effect=fake_list),
        patch("src.lake.service.lake_s3.get_bytes", side_effect=fake_get),
    ):
        created = client.put(
            "/lake/objects",
            headers=auth_headers,
            data={"key": "inbox/notes.txt"},
            files={"file": ("notes.txt", io.BytesIO(b"hello lake"), "text/plain")},
        )
        assert created.status_code == 200, created.text
        assert created.json()["key"] == "inbox/notes.txt"
        assert created.json()["s3_key"] == "raw/inbox/notes.txt"

        json_put = client.post(
            "/lake/objects/json",
            headers=auth_headers,
            json={
                "key": "inbox/b64.txt",
                "content_base64": base64.b64encode(b"via-json").decode("ascii"),
                "content_type": "text/plain",
            },
        )
        assert json_put.status_code == 200, json_put.text

        listed = client.get(
            "/lake/objects",
            headers=auth_headers,
            params={"prefix": "inbox/"},
        )
        assert listed.status_code == 200
        keys = {item["key"] for item in listed.json()["objects"]}
        assert "inbox/notes.txt" in keys
        assert "inbox/b64.txt" in keys

        fetched = client.get("/lake/objects/inbox/notes.txt", headers=auth_headers)
        assert fetched.status_code == 200
        assert fetched.content == b"hello lake"


def test_objects_reject_path_traversal(client, auth_headers, lake_env):
    with patch("src.lake.service.lake_s3.put_bytes") as mocked:
        resp = client.post(
            "/lake/objects/json",
            headers=auth_headers,
            json={
                "key": "../escape.txt",
                "content_base64": base64.b64encode(b"x").decode("ascii"),
            },
        )
        assert resp.status_code == 400
        mocked.assert_not_called()


def test_query_select(client, auth_headers, lake_env):
    posted = client.post(
        "/lake/query",
        headers=auth_headers,
        json={"sql": "select 1 as n"},
    )
    assert posted.status_code == 200, posted.text
    payload = posted.json()
    assert payload["columns"] == ["n"]
    assert payload["row_count"] == 1
    assert payload["rows"] == [[1]]
    assert payload["engine"] == "duckdb"


def test_query_rejects_writes(client, auth_headers, lake_env):
    resp = client.post(
        "/lake/query",
        headers=auth_headers,
        json={"sql": "drop table foo"},
    )
    assert resp.status_code == 400


def test_backup_validation(client, auth_headers, lake_env):
    resp = client.post(
        "/backup",
        headers=auth_headers,
        data={"instance_id": "../bad", "kind": "hermes"},
        files={
            "archive": (
                "opt-data.tar.zst",
                io.BytesIO(b"x"),
                "application/octet-stream",
            )
        },
    )
    assert resp.status_code == 400


def test_vectordb_backup_kind_prefix(client, auth_headers, lake_env):
    stored: dict[str, bytes] = {}

    def fake_put(key, body, *, content_type="application/octet-stream", metadata=None):
        stored[key] = body
        return key

    with patch("src.lake.service.lake_s3.put_bytes", side_effect=fake_put):
        upload = client.post(
            "/backup",
            headers=auth_headers,
            data={"instance_id": "hermes-1", "kind": "vectordb"},
            files={
                "archive": (
                    "memories.dump",
                    io.BytesIO(b"pg-dump"),
                    "application/octet-stream",
                )
            },
        )
    assert upload.status_code == 200, upload.text
    payload = upload.json()
    assert payload["kind"] == "vectordb"
    assert payload["prefix"].startswith("hermes/hermes-1/memories/")
    assert payload["archive_key"].endswith("memories.dump")
    assert any("/memories/" in k for k in stored)


def test_dapp_backup_kind_rejected(client, auth_headers, lake_env):
    """kind=dapp is rejected — clone via per-plane AI exports instead."""
    upload = client.post(
        "/backup",
        headers=auth_headers,
        data={"instance_id": "hermes-1", "kind": "dapp"},
        files={
            "archive": (
                "dapp-backup.zip",
                io.BytesIO(b"dapp-zip"),
                "application/zip",
            )
        },
    )
    # FastAPI rejects Literal mismatch with 422; service also rejects if reached.
    assert upload.status_code in (400, 422)


def test_list_backups_kind_hermes_and_vectordb(monkeypatch, lake_env):
    from src.lake import service as lake_service

    monkeypatch.setattr(lake_service.lake_s3, "lake_configured", lambda: True)

    def fake_list(prefix, *, max_keys=1000, continuation_token=None, delimiter=None):
        objects = [
            {
                "key": "hermes/i1/backups/20260515T120000Z/archive.zip",
                "size": 10,
            },
            {
                "key": "hermes/i1/memories/20260515T130000Z/memories.dump",
                "size": 20,
            },
            {
                # Live memories objects must not appear as park uploads.
                "key": "hermes/i1/memories/staging/abc.json",
                "size": 5,
            },
        ]
        return {
            "objects": [o for o in objects if o["key"].startswith(prefix)],
            "prefix": prefix,
            "is_truncated": False,
            "next_continuation_token": None,
            "common_prefixes": [],
        }

    monkeypatch.setattr(lake_service.lake_s3, "list_keys", fake_list)

    hermes_only = lake_service.list_backups(instance_id="i1", kind="hermes")
    assert len(hermes_only) == 1
    assert hermes_only[0]["prefix"] == "hermes/i1/backups/20260515T120000Z/"
    assert hermes_only[0]["kind"] == "hermes"

    vectordb_only = lake_service.list_backups(instance_id="i1", kind="vectordb")
    assert len(vectordb_only) == 1
    assert vectordb_only[0]["kind"] == "vectordb"
    assert vectordb_only[0]["prefix"] == "hermes/i1/memories/20260515T130000Z/"


def test_validate_kind_rejects_dapp():
    from src.lake import service as lake_service
    from src.lake.errors import LakeValidationError

    with pytest.raises(LakeValidationError, match="kind=dapp"):
        lake_service._validate_kind("dapp")
    assert lake_service._zone_for_kind("hermes") == "backups"
    assert lake_service._zone_for_kind("vectordb") == "memories"
    with pytest.raises(LakeValidationError, match="hermes.*vectordb"):
        lake_service._validate_kind("other")

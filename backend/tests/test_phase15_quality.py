import json
import sqlite3
from contextlib import closing

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError

from app.application import create_app
from app.core.config import Settings
from app.core.sqlite_backup import create, restore


def test_oversized_stream_is_rejected_without_dispatch(settings):
    settings.agentguard_max_request_bytes = 1024
    app = create_app(settings)
    calls = []

    @app.post("/echo")
    def echo(payload: dict):
        calls.append(payload)
        return payload

    def chunks():
        yield b" " * 512
        yield b" " * 513

    with TestClient(app) as client:
        response = client.post(
            "/echo", content=chunks(), headers={"Origin": settings.cors_origins[0]}
        )
        assert response.status_code == 413
        assert response.json()["code"] == "REQUEST_TOO_LARGE"
        assert (
            response.headers["access-control-allow-origin"] == settings.cors_origins[0]
        )
        assert not calls
        assert client.post("/echo", json={"ready": True}).json() == {"ready": True}


def test_origins_and_credential_redaction(settings):
    with pytest.raises(ValidationError):
        Settings(cors_origins=["*"])
    settings.agentguard_llm_api_key = SecretStr("synthetic-model-key")
    with TestClient(create_app(settings)) as client:
        client.app.state.logger.warning("Authorization: Bearer fixture-value")
        client.app.state.logger.warning(
            "Credentials were supplied: synthetic-model-key"
        )
        assert (
            client.get(
                "/api/v1/health", headers={"Origin": "http://site.invalid"}
            ).headers.get("access-control-allow-origin")
            is None
        )
    log = (settings.log_dir / "agentguard.log").read_text(encoding="utf-8")
    assert "fixture-value" not in log
    assert "synthetic-model-key" not in log
    assert "[REDACTED]" in log


def test_health_reports_storage_and_core_separately(settings, tmp_path):
    settings.agentguard_chroma_dir = tmp_path / "chroma"
    settings.agentguard_report_output_dir = tmp_path / "reports"
    settings.agentguard_llm_api_key = settings.deepseek_api_key = (
        settings.openai_api_key
    ) = None
    with TestClient(create_app(settings)) as client:
        ready = client.get("/api/v1/health/ready")
        assert ready.status_code == 503
        assert ready.json()["checks"]["tasks"] == "unavailable"
        dependencies = client.get("/api/v1/health/dependencies")
        assert dependencies.status_code == 200
        assert dependencies.json()["checks"]["chroma"] == "ready"
        assert dependencies.json()["checks"]["report_storage"] == "ready"
    assert dependencies.json()["checks"]["model_configuration"] == "unconfigured"


def test_sqlite_backup_restores_committed_wal_and_rejects_tampering(tmp_path):
    source = tmp_path / "live.sqlite"
    bundle = tmp_path / "backup"
    target = tmp_path / "restored.sqlite"
    with closing(sqlite3.connect(source)) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE alembic_version (version_num TEXT NOT NULL)")
        db.execute("INSERT INTO alembic_version VALUES ('test_revision')")
        db.commit()
        create(source, bundle)
        restore(bundle, target)
        with closing(sqlite3.connect(target)) as copy:
            assert copy.execute(
                "SELECT version_num FROM alembic_version"
            ).fetchone() == ("test_revision",)
        with pytest.raises(FileExistsError):
            restore(bundle, target)
        manifest = bundle / "manifest.json"
        metadata = json.loads(manifest.read_text(encoding="utf-8"))
        metadata["sha256"] = "0" * 64
        manifest.write_text(json.dumps(metadata), encoding="utf-8")
        rejected = tmp_path / "rejected.sqlite"
        with pytest.raises(ValueError, match="checksum"):
            restore(bundle, rejected)
        assert not rejected.exists()

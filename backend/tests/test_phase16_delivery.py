import sqlite3
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from app.application import create_app
from app.core.data_bundle import recover, snapshot
from app.local_runtime import LocalHost, install_ui


def test_production_spa_and_api_have_distinct_fallbacks(settings, tmp_path):
    dist = tmp_path / "web"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<title>AgentGuard</title>", encoding="utf-8")
    (dist / "assets/app.js").write_text("export {}", encoding="utf-8")
    app = create_app(settings, root_identity=False)
    app.add_middleware(LocalHost)
    install_ui(app, dist, settings.api_prefix)
    with TestClient(app, base_url="http://127.0.0.1") as client:
        assert "<title>AgentGuard</title>" in client.get("/system").text
        assert client.get("/assets/app.js").text == "export {}"
        assert client.get("/api/v1/health").json()["status"] == "healthy"
        assert client.get("/api/v1/missing").status_code == 404
        assert client.get("/missing.css").status_code == 404
        assert client.get("/", headers={"Host": "example.invalid"}).status_code == 400
        assert client.get("/api/v1/health/runtime").json()["sandbox"] == "static_only"


def test_combined_backup_verifies_and_restores_to_new_directory(
    settings, tmp_path, monkeypatch
):
    database = tmp_path / "original.db"
    settings.database_url = f"sqlite:///{database.as_posix()}"
    settings.agentguard_chroma_dir = tmp_path / "chroma"
    settings.agentguard_report_output_dir = tmp_path / "reports"
    settings.agentguard_langgraph_checkpoint_db_path = tmp_path / "workflow.db"
    monkeypatch.setattr("app.core.data_bundle.get_settings", lambda: settings)
    with closing(sqlite3.connect(database)) as db:
        db.executescript(
            "CREATE TABLE alembic_version (version_num TEXT); "
            "INSERT INTO alembic_version VALUES ('0012_reports'); "
            "CREATE TABLE report_catalog (id TEXT, project_id INTEGER); "
            "CREATE TABLE report_artifacts (report_id TEXT, format TEXT, digest TEXT);"
        )
    settings.agentguard_chroma_dir.mkdir()
    with closing(
        sqlite3.connect(settings.agentguard_chroma_dir / "chroma.sqlite3")
    ) as vectors:
        vectors.execute("CREATE TABLE collections (name TEXT)")
        vectors.commit()
    bundle = tmp_path / "backup"
    snapshot(bundle)
    destination = tmp_path / "restored"
    recover(bundle, destination)
    assert (destination / "agentguard.db").is_file()
    assert (destination / "chroma/chroma.sqlite3").is_file()
    with (bundle / "chroma/chroma.sqlite3").open("ab") as tampered:
        tampered.write(b"tampered")
    failed = tmp_path / "rejected"
    with pytest.raises(ValueError, match="manifest"):
        recover(bundle, failed)
    assert not failed.exists()
    assert database.is_file()

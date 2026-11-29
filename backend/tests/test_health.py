from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.application import create_app
from app.core.config import Settings


def test_root_uses_configured_metadata(settings: Settings) -> None:
    settings.app_name = "Local AgentGuard"
    settings.app_version = "1.2.3"
    with TestClient(create_app(settings)) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {
        "application": "Local AgentGuard",
        "version": "1.2.3",
        "status": "running",
    }


def test_service_health(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "service": "AgentGuard Backend"}


def test_database_health(client: TestClient) -> None:
    response = client.get("/api/v1/health/database")
    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "database": "SQLite",
        "connected": True,
    }


def test_real_database_open_failure_returns_503(
    settings: Settings, tmp_path: Path
) -> None:
    settings.database_url = f"sqlite:///{tmp_path.as_posix()}"
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/v1/health").status_code == 200
        response = client.get("/api/v1/health/database")
    assert response.status_code == 503
    assert response.json() == {
        "code": "DATABASE_UNAVAILABLE",
        "message": "数据库暂时不可用",
    }


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_documentation(client: TestClient, path: str) -> None:
    response = client.get(path)
    assert response.status_code == 200
    if path == "/openapi.json":
        assert (
            "503"
            in response.json()["paths"]["/api/v1/health/database"]["get"]["responses"]
        )


def test_configured_prefix_and_cors(settings: Settings) -> None:
    settings.api_prefix = "/local"
    origin = settings.cors_origins[0]
    with TestClient(create_app(settings)) as client:
        response = client.get("/local/health", headers={"Origin": origin})
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == origin
        assert client.get("/api/v1/health").status_code == 404


def test_logging_and_resource_shutdown(settings: Settings) -> None:
    app = create_app(settings)
    for _ in range(2):
        with TestClient(app):
            assert len(app.state.logger.handlers) == 2
            pool = app.state.database.engine.pool
            assert pool.checkedin() == 1
        assert not app.state.logger.handlers
        assert pool.checkedin() == 0
    log = (settings.log_dir / "agentguard.log").read_text(encoding="utf-8")
    assert log.count("Backend started") == 2
    assert log.count("database engine disposed") == 2

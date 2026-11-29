from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.application import create_app
from app.core.config import Settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    database = tmp_path / "database" / "test.db"
    return Settings(
        app_name="AgentGuard",
        app_version="1.0.0",
        debug=False,
        api_prefix="/api/v1",
        host="127.0.0.1",
        port=8000,
        log_level="INFO",
        database_url=f"sqlite:///{database.as_posix()}",
        log_dir=tmp_path / "logs",
        cors_origins=["http://localhost:5173"],
    )


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client

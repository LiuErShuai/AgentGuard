import json
from pathlib import Path
from unittest.mock import patch

import pytest
from pydantic import ValidationError
from pydantic_settings import DotEnvSettingsSource
from sqlalchemy.engine import make_url

from app.core import config
from app.core.config import DEFAULT_DATABASE, PROJECT_ROOT, Settings


@pytest.fixture(autouse=True)
def clean_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)


def test_defaults() -> None:
    settings = Settings()
    assert (settings.app_name, settings.app_version) == ("AgentGuard", "1.0.0")
    assert (settings.host, settings.port) == ("127.0.0.1", 8000)
    assert (settings.api_prefix, settings.log_level, settings.debug) == (
        "/api/v1",
        "INFO",
        False,
    )
    assert settings.log_dir == PROJECT_ROOT / "data" / "logs"
    assert Path(make_url(settings.database_url).database or "") == DEFAULT_DATABASE
    assert settings.checkpoint_db_path == (
        PROJECT_ROOT / "data" / "database" / "agentguard.workflows.db"
    )
    assert settings.cors_origins == ["http://127.0.0.1:5173", "http://localhost:5173"]


def test_project_file_overrides_and_json_cors(tmp_path, monkeypatch):
    path = tmp_path / "agentguard.config.json"
    path.write_text(
        json.dumps(
            {
                "app_name": "Local AgentGuard",
                "host": "127.0.0.1",
                "port": 9001,
                "api_prefix": "/local/v1",
                "frontend_host": "localhost",
                "frontend_port": 7000,
                "log_level": "warning",
                "cors_origins": ["http://localhost:7000"],
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(config, "PROJECT_CONFIG_FILE", path)
    monkeypatch.setenv("PORT", "9999")
    monkeypatch.setenv("LOG_LEVEL", "critical")
    monkeypatch.setenv("CORS_ORIGINS", "invalid-json")
    monkeypatch.setenv("DATABASE_URL", "ignored")
    monkeypatch.setenv("AGENTGUARD_APPROVAL_PRINCIPALS", "invalid-json")
    settings = config.get_settings.__wrapped__()
    assert settings.app_name == "Local AgentGuard"
    assert settings.port == 9001
    assert settings.log_level == "WARNING"
    assert settings.cors_origins == ["http://localhost:7000"]
    assert settings.frontend_port == 7000
    assert not settings.agentguard_approval_principals
    assert settings.checkpoint_db_path == DEFAULT_DATABASE.with_suffix(".workflows.db")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("port", 0),
        ("port", 65536),
        ("log_level", "verbose"),
        ("api_prefix", "/api/"),
        ("api_prefix", "api"),
        ("database_url", "postgresql://localhost/db"),
        ("database_url", "sqlite://"),
        ("database_url", "sqlite:///:memory:"),
    ],
)
def test_invalid_settings(field: str, value: str | int) -> None:
    with pytest.raises(ValidationError) as exc:
        Settings(**{field: value})
    assert exc.value.errors()[0]["loc"] == (field,)


def test_paths_are_independent_of_working_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv(
        "AGENTGUARD_LANGGRAPH_CHECKPOINT_DB_PATH", str(tmp_path / "legacy.db")
    )
    assert Path(make_url(Settings().database_url).database or "") == DEFAULT_DATABASE
    settings = Settings(database_url="sqlite:///data/database/alternate.db")
    assert Path(make_url(settings.database_url).database or "") == (
        PROJECT_ROOT / "data" / "database" / "alternate.db"
    )
    assert settings.checkpoint_db_path == (
        PROJECT_ROOT / "data" / "database" / "alternate.workflows.db"
    )


def test_no_dotenv_files_are_loaded() -> None:
    with patch.object(DotEnvSettingsSource, "_read_env_file") as read_file:
        assert Settings().model_config["env_file"] is None
    read_file.assert_not_called()

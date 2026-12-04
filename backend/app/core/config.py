import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import (
    BaseSettings,
    EnvSettingsSource,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

from app.approvals.schemas import Principal
from app.risk_engine.schemas import RuleOptions, ScoringWeights

PROJECT_ROOT = Path(__file__).resolve().parents[3]
PROJECT_CONFIG_FILE = PROJECT_ROOT / "agentguard.config.json"
MODEL_ENV_KEYS = {"openai_api_key", "openai_base_url", "openai_model"}
DEFAULT_DATABASE = PROJECT_ROOT / "data" / "database" / "agentguard.db"
PRODUCT_VERSION = (PROJECT_ROOT / "VERSION").read_text(encoding="utf-8").strip()


def project_path(path: Path) -> Path:
    return (PROJECT_ROOT / path).resolve()


def checkpoint_path_for_database(database: Path) -> Path:
    return database.with_suffix(".workflows.db")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=None, hide_input_in_errors=True, populate_by_name=True
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: EnvSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # Only the three OpenAI-compatible connection values come from the environment.
        env_settings.env_vars = {
            name: value
            for name, value in env_settings.env_vars.items()
            if name.casefold() in MODEL_ENV_KEYS
        }
        return init_settings, env_settings

    app_name: str = "AgentGuard"
    app_version: str = PRODUCT_VERSION
    debug: bool = False
    api_prefix: str = "/api/v1"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535, strict=True)
    frontend_host: str = "127.0.0.1"
    frontend_port: int = Field(default=5173, ge=1, le=65535, strict=True)
    log_level: str = "INFO"
    database_url: str = f"sqlite:///{DEFAULT_DATABASE.as_posix()}"
    log_dir: Path = PROJECT_ROOT / "data" / "logs"
    cors_origins: list[str] = Field(default_factory=list)
    agentguard_max_request_bytes: int = Field(
        default=2 * 1024**2, ge=1024, le=32 * 1024**2
    )
    agentguard_git_timeout_seconds: float = Field(default=30, gt=0, le=120)
    agentguard_max_changed_files: int = Field(default=1000, ge=1, le=1000)
    agentguard_max_file_patch_bytes: int = Field(default=524_288, ge=64, le=1_048_576)
    agentguard_max_total_patch_bytes: int = Field(
        default=10_485_760, ge=64, le=20_971_520
    )
    agentguard_max_commit_page_size: int = Field(default=100, ge=1, le=100)
    agentguard_ast_max_file_bytes: int = Field(default=1_048_576, ge=1, le=2_097_152)
    agentguard_ast_max_files: int = Field(default=500, ge=1, le=1000)
    agentguard_ast_max_nodes: int = Field(default=100_000, ge=1, le=200_000)
    agentguard_ast_max_depth: int = Field(default=200, ge=1, le=250)
    agentguard_ast_timeout_seconds: float = Field(default=30, gt=0, le=120)
    agentguard_ast_max_concurrent: int = Field(default=2, ge=1, le=4)
    agentguard_graph_max_nodes: int = Field(default=10_000, ge=1, le=20_000)
    agentguard_graph_max_edges: int = Field(default=50_000, ge=1, le=100_000)
    agentguard_graph_max_depth: int = Field(default=20, ge=1, le=40)
    agentguard_graph_max_paths: int = Field(default=20, ge=1, le=30)
    agentguard_graph_max_response_nodes: int = Field(default=1000, ge=1, le=1000)
    agentguard_graph_max_concurrent: int = Field(default=2, ge=1, le=4)
    agentguard_chroma_dir: Path = PROJECT_ROOT / "data" / "chroma"
    agentguard_embedding_provider: Literal["local", "onnx", "openai"] = "local"
    agentguard_embedding_model: str = Field(default="", max_length=128)
    agentguard_embedding_model_version: str = Field(default="", max_length=80)
    agentguard_embedding_dimension: int = Field(default=384, ge=16, le=4096)
    agentguard_embedding_base_url: SecretStr | None = None
    agentguard_embedding_api_key: SecretStr | None = None
    agentguard_embedding_timeout: float = Field(default=60, gt=0, le=120)
    agentguard_embedding_max_retries: int = Field(default=3, ge=0, le=5)
    agentguard_kb_embedding_batch_size: int = Field(default=32, ge=1, le=64)
    agentguard_kb_max_file_bytes: int = Field(default=1_048_576, ge=128, le=2_097_152)
    agentguard_kb_max_files: int = Field(default=2000, ge=1, le=5000)
    agentguard_kb_chunk_size: int = Field(default=1200, ge=128, le=4000)
    agentguard_kb_chunk_overlap: int = Field(default=150, ge=0, le=1000)
    agentguard_kb_max_chunks: int = Field(default=50_000, ge=1, le=100_000)
    agentguard_kb_top_k: int = Field(default=5, ge=1, le=20)
    agentguard_kb_max_top_k: int = Field(default=20, ge=1, le=50)
    agentguard_kb_max_context_chars: int = Field(default=20_000, ge=256, le=80_000)
    agentguard_kb_max_concurrent: int = Field(default=2, ge=1, le=4)
    agentguard_kb_timeout_seconds: float = Field(default=300, gt=0, le=1800)
    openai_api_key: SecretStr | None = None
    openai_base_url: SecretStr | None = None
    openai_model: str = Field(default="", max_length=128)
    agentguard_llm_timeout: float = Field(default=60, gt=0, le=180)
    agentguard_llm_use_system_proxy: bool = True
    agentguard_llm_max_retries: int = Field(default=2, ge=0, le=4)
    agentguard_llm_temperature: float = Field(default=0.2, ge=0, le=2)
    agentguard_llm_max_tokens: int = Field(default=4096, ge=32, le=16384)
    agentguard_llm_stream_enabled: bool = True
    agentguard_llm_tool_enabled: bool = True
    agentguard_llm_disabled_tools: list[str] = Field(
        default_factory=list, max_length=30
    )
    agentguard_llm_json_enabled: bool = True
    agentguard_llm_max_tool_rounds: int = Field(default=3, ge=1, le=6)
    agentguard_llm_max_tool_calls: int = Field(default=5, ge=1, le=12)
    agentguard_llm_tool_timeout: float = Field(default=15, gt=0, le=60)
    agentguard_llm_max_concurrent: int = Field(default=3, ge=1, le=12)
    agentguard_llm_max_messages: int = Field(default=30, ge=2, le=60)
    agentguard_llm_max_context_chars: int = Field(default=20000, ge=1000, le=60000)
    agentguard_llm_max_output_chars: int = Field(default=20000, ge=64, le=60000)

    @property
    def checkpoint_db_path(self) -> Path:
        database = Path(make_url(self.database_url).database or "")
        return checkpoint_path_for_database(database)

    agentguard_langgraph_max_parallel_agents: int = Field(default=4, ge=1, le=8)
    agentguard_langgraph_disabled_agents: list[
        Literal[
            "change_analysis",
            "code_structure",
            "dependency_impact",
            "knowledge",
            "test_impact",
        ]
    ] = Field(default_factory=list, max_length=5)
    agentguard_langgraph_max_active_workflows: int = Field(default=3, ge=1, le=8)
    agentguard_langgraph_max_retries: int = Field(default=2, ge=0, le=3)
    agentguard_langgraph_max_reanalysis: int = Field(default=1, ge=0, le=2)
    agentguard_langgraph_agent_timeout: float = Field(default=120, gt=0, le=300)
    agentguard_langgraph_workflow_timeout: float = Field(default=600, gt=0, le=1800)
    agentguard_langgraph_max_findings: int = Field(default=100, ge=1, le=100)
    agentguard_langgraph_max_evidence: int = Field(default=200, ge=1, le=200)
    agentguard_langgraph_max_output_tokens: int = Field(default=1800, ge=128, le=4096)
    agentguard_langgraph_enable_review_interrupt: bool = False
    agentguard_approval_enabled: bool = True
    agentguard_approval_principals: list[Principal] = Field(
        default_factory=list, max_length=100
    )
    agentguard_approval_default_timeout: int = Field(default=1440, ge=1, le=10080)
    agentguard_approval_max_reviewers: int = Field(default=10, ge=2, le=10)
    agentguard_approval_max_steps: int = Field(default=5, ge=1, le=10)
    agentguard_approval_allow_delegation: bool = True
    agentguard_approval_auto_expire: bool = True
    agentguard_approval_reminder_enabled: bool = True
    agentguard_approval_resume_timeout: float = Field(default=60, gt=0, le=120)
    agentguard_remediation_enabled: bool = True
    agentguard_remediation_workspace_dir: Path = PROJECT_ROOT / "data" / "workspace"
    agentguard_remediation_max_patch_files: int = Field(default=5, ge=1, le=10)
    agentguard_remediation_max_patch_lines: int = Field(default=300, ge=1, le=800)
    agentguard_remediation_max_retries: int = Field(default=2, ge=0, le=5)
    agentguard_task_max_concurrent: int = Field(default=6, ge=1, le=16)
    agentguard_task_queue_capacity: int = Field(default=100, ge=1, le=1000)
    agentguard_task_max_retries: int = Field(default=2, ge=0, le=5)
    agentguard_task_default_timeout: int = Field(default=600, ge=1, le=3600)
    agentguard_task_max_per_project: int = Field(default=2, ge=1, le=16)
    agentguard_task_recovery_enabled: bool = True
    agentguard_task_log_retention_days: int = Field(default=30, ge=1, le=365)
    agentguard_task_event_retention_days: int = Field(default=30, ge=1, le=365)
    agentguard_task_shutdown_timeout: int = Field(default=30, ge=1, le=120)
    agentguard_task_log_max_bytes: int = Field(default=10485760, ge=4096, le=104857600)
    agentguard_sse_heartbeat_seconds: int = Field(default=15, ge=1, le=60)
    agentguard_sse_max_connections: int = Field(default=50, ge=1, le=200)
    agentguard_sse_replay_limit: int = Field(default=1000, ge=1, le=5000)
    agentguard_report_output_dir: Path = PROJECT_ROOT / "data" / "reports"
    agentguard_report_max_size_mb: int = Field(default=20, ge=1, le=100)
    agentguard_report_max_concurrent: int = Field(default=2, ge=1, le=6)
    agentguard_report_timeout_seconds: int = Field(default=120, ge=1, le=1800)
    agentguard_report_max_findings: int = Field(default=500, ge=1, le=1500)
    agentguard_report_max_evidence: int = Field(default=1000, ge=1, le=3000)
    agentguard_dashboard_default_days: int = Field(default=30, ge=1, le=365)
    agentguard_statistics_max_days: int = Field(default=365, ge=1, le=365)
    agentguard_graph_max_visible_nodes: int = Field(default=300, ge=1, le=1000)
    agentguard_graph_max_visible_edges: int = Field(default=1000, ge=1, le=4000)

    @field_validator("agentguard_approval_principals")
    @classmethod
    def unique_approval_principals(cls, values):
        if len({item.user_id for item in values}) != len(values) or len(
            {item.token_hash for item in values}
        ) != len(values):
            raise ValueError("Approval IDs and credentials must be unique")
        return values

    agentguard_risk_scoring_version: str = Field(
        default="1.0", pattern=r"^[a-zA-Z0-9_.-]{1,40}$"
    )
    agentguard_risk_rule_set_version: str = Field(
        default="1.0", pattern=r"^[a-zA-Z0-9_.-]{1,40}$"
    )
    agentguard_risk_report_version: str = Field(
        default="1.0", pattern=r"^[a-zA-Z0-9_.-]{1,40}$"
    )
    agentguard_risk_weights: ScoringWeights = Field(default_factory=ScoringWeights)
    agentguard_risk_rules: RuleOptions = Field(default_factory=RuleOptions)
    agentguard_risk_max_findings: int = Field(default=100, ge=1, le=100)
    agentguard_risk_graph_max_nodes: int = Field(default=160, ge=12, le=350)
    agentguard_risk_history_limit: int = Field(default=30, ge=2, le=100)
    agentguard_risk_report_timeout: float = Field(default=20, gt=0, le=120)
    agentguard_risk_enable_ai_explanation: bool = False
    agentguard_llm_price_table: dict[str, dict[str, float]] = Field(
        default_factory=dict
    )

    @field_validator("debug", mode="before")
    @classmethod
    def release_mode(cls, value):
        return (
            False
            if isinstance(value, str) and value.casefold().strip() == "release"
            else value
        )

    @field_validator("cors_origins")
    @classmethod
    def validate_origins(cls, values: list[str]) -> list[str]:
        for value in values:
            origin = urlsplit(value)
            if (
                origin.scheme not in {"http", "https"}
                or not origin.hostname
                or origin.username is not None
                or origin.path
                or origin.query
                or origin.fragment
                or "*" in value
                or any(character.isspace() for character in value)
            ):
                raise ValueError("Expected explicit HTTP origins")
        return values

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, value: str) -> str:
        level = value.upper()
        if level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("Unsupported log level")
        return level

    @field_validator("api_prefix")
    @classmethod
    def validate_api_prefix(cls, value: str) -> str:
        if not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)+", value):
            raise ValueError("Expected a path such as /api/v1 without a trailing slash")
        return value

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        try:
            url = make_url(value)
        except ArgumentError:
            raise ValueError("Expected a SQLite file URL") from None
        if (
            url.drivername not in {"sqlite", "sqlite+pysqlite"}
            or not url.database
            or url.database == ":memory:"
            or url.database.startswith("file:")
            or url.query
            or any(
                part is not None
                for part in (url.host, url.port, url.username, url.password)
            )
        ):
            raise ValueError("Expected a SQLite file URL without connection parameters")
        path = project_path(Path(url.database))
        return str(url.set(database=path.as_posix()))

    @field_validator(
        "log_dir",
        "agentguard_chroma_dir",
        "agentguard_report_output_dir",
        "agentguard_remediation_workspace_dir",
    )
    @classmethod
    def normalize_data_path(cls, value: Path) -> Path:
        return project_path(value)

    @model_validator(mode="after")
    def default_frontend_origins(self) -> "Settings":
        if "cors_origins" not in self.model_fields_set:
            hosts = (self.frontend_host, "localhost", "127.0.0.1")
            self.cors_origins = [
                f"http://{f'[{host}]' if ':' in host else host}:{self.frontend_port}"
                for host in dict.fromkeys(hosts)
            ]
        return self


def read_project_config() -> dict:
    config = json.loads(PROJECT_CONFIG_FILE.read_text(encoding="utf-8-sig"))
    if not isinstance(config, dict):
        raise ValueError("Project configuration must be a JSON object")
    if any(name.casefold() in MODEL_ENV_KEYS for name in config):
        raise ValueError(
            "OpenAI connection settings must come from Windows environment"
        )
    if {"host", "port", "api_prefix", "frontend_host", "frontend_port"} - config.keys():
        raise ValueError("Project configuration is missing a required network setting")
    return config


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(**read_project_config())

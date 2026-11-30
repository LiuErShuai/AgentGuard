import re
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATABASE = PROJECT_ROOT / "data" / "database" / "agentguard.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=None, hide_input_in_errors=True, populate_by_name=True
    )

    app_name: str = "AgentGuard"
    app_version: str = "1.0.0"
    debug: bool = False
    api_prefix: str = "/api/v1"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    log_level: str = "INFO"
    database_url: str = f"sqlite:///{DEFAULT_DATABASE.as_posix()}"
    log_dir: Path = PROJECT_ROOT / "data" / "logs"
    cors_origins: list[str] = ["http://127.0.0.1:5173", "http://localhost:5173"]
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
    agentguard_embedding_provider: Literal["local", "onnx", "openai"] = Field(
        default="local",
        validation_alias=AliasChoices(
            "AGENTGUARD_EMBEDDING_PROVIDER", "EMBEDDING_PROVIDER"
        ),
    )
    agentguard_embedding_model: str = Field(
        default="",
        max_length=128,
        validation_alias=AliasChoices("AGENTGUARD_EMBEDDING_MODEL", "EMBEDDING_MODEL"),
    )
    agentguard_embedding_model_version: str = Field(
        default="",
        max_length=80,
        validation_alias=AliasChoices(
            "AGENTGUARD_EMBEDDING_MODEL_VERSION", "EMBEDDING_MODEL_VERSION"
        ),
    )
    agentguard_embedding_dimension: int = Field(
        default=384,
        ge=16,
        le=4096,
        validation_alias=AliasChoices(
            "AGENTGUARD_EMBEDDING_DIMENSION", "EMBEDDING_DIMENSION"
        ),
    )
    agentguard_embedding_base_url: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "AGENTGUARD_EMBEDDING_BASE_URL", "EMBEDDING_BASE_URL"
        ),
    )
    agentguard_embedding_api_key: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "AGENTGUARD_EMBEDDING_API_KEY", "EMBEDDING_API_KEY"
        ),
    )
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
    agentguard_llm_provider: Literal["deepseek", "openai"] = "deepseek"
    agentguard_llm_base_url: SecretStr = Field(
        default=SecretStr("https://api.deepseek.com"),
        validation_alias=AliasChoices(
            "AGENTGUARD_LLM_BASE_URL", "DEEPSEEK_BASE_URL", "OPENAI_BASE_URL"
        ),
    )
    agentguard_llm_api_key: SecretStr | None = None
    deepseek_api_key: SecretStr | None = None
    openai_api_key: SecretStr | None = None
    agentguard_llm_model: str = Field(
        default="",
        max_length=128,
        validation_alias=AliasChoices(
            "AGENTGUARD_LLM_MODEL", "DEEPSEEK_MODEL", "OPENAI_MODEL"
        ),
    )
    agentguard_llm_timeout: float = Field(default=60, gt=0, le=180)
    agentguard_llm_max_retries: int = Field(default=2, ge=0, le=4)
    agentguard_llm_temperature: float = Field(default=0.2, ge=0, le=2)
    agentguard_llm_max_tokens: int = Field(default=4096, ge=32, le=16384)
    agentguard_llm_stream_enabled: bool = True
    agentguard_llm_thinking_mode: Literal["disabled", "enabled"] = "disabled"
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
    agentguard_llm_log_content: Literal["metadata"] = "metadata"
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
        path = (PROJECT_ROOT / url.database).resolve()
        return str(url.set(database=path.as_posix()))

    @field_validator("log_dir", "agentguard_chroma_dir")
    @classmethod
    def normalize_log_dir(cls, value: Path) -> Path:
        return (PROJECT_ROOT / value).resolve()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

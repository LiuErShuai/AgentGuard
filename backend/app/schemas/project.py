from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

from app.models.project import ProjectStatus

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
Language = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
]
Description = Annotated[str, StringConstraints(max_length=2000)]


class ProjectValidationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repository_path: Annotated[
        str, StringConstraints(strip_whitespace=True, max_length=32767)
    ]

    @field_validator("repository_path")
    @classmethod
    def local_absolute_path(cls, value: str) -> str:
        if (
            "\x00" in value
            or not Path(value).is_absolute()
            or value.startswith(("\\\\", "//"))
        ):
            raise ValueError("必须提供本地绝对路径")
        return value


class ProjectCreate(ProjectValidationRequest):
    name: Name
    description: Description | None = None
    language: Language = "Python"


class ProjectUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name | None = None
    description: Description | None = None
    language: Language | None = None

    @field_validator("name", "language")
    @classmethod
    def reject_explicit_null(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("该字段不能为空")
        return value


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    repository_path: str
    language: str
    current_branch: str | None
    head_commit: str | None
    status: ProjectStatus
    last_checked_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @field_validator("last_checked_at", "created_at", "updated_at")
    @classmethod
    def as_utc(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class ProjectQuery(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    keyword: str | None = Field(default=None, max_length=200)
    status: ProjectStatus | None = None
    sort_by: Literal[
        "created_at",
        "updated_at",
        "last_checked_at",
        "name",
        "language",
        "current_branch",
        "status",
    ] = "created_at"
    sort_order: Literal["asc", "desc"] = "desc"


class ProjectListResponse(BaseModel):
    items: list[ProjectResponse]
    total: int
    page: int
    page_size: int


class ProjectValidationResponse(BaseModel):
    valid: bool
    repository_path: str
    current_branch: str | None = None
    head_commit: str | None = None
    has_commits: bool = False
    status: ProjectStatus
    code: str | None = None
    message: str | None = None


class ProjectStatisticsResponse(BaseModel):
    total: int = 0
    active: int = 0
    empty: int = 0
    missing: int = 0
    invalid: int = 0
    unavailable: int = 0

from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, Field

from app.schemas.git_history import PageQuery, UtcTime


class AnalysisSummary(BaseModel):
    id: int
    comparison_id: int
    project_id: int
    project_name: str
    base_commit_sha: str | None
    target_commit_sha: str
    status: str
    analyzer_version: str
    parser_version: str
    analysis_options: dict
    statistics: dict
    warnings: list[str]
    created_at: UtcTime
    completed_at: UtcTime


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


class FileQuery(PageQuery):
    status: (
        Literal["completed", "partial", "unsupported", "skipped", "failed"] | None
    ) = None
    keyword: str = Field(default="", max_length=200)


class DetailQuery(PageQuery):
    file_id: int | None = Field(default=None, ge=1, le=2**63 - 1)
    side: Literal["base", "target"] | None = None


class ChangesQuery(DetailQuery):
    change_type: (
        Literal[
            "added", "deleted", "modified", "unchanged", "moved", "renamed", "unknown"
        ]
        | None
    ) = None
    symbol_type: (
        Literal[
            "module",
            "function",
            "async_function",
            "class",
            "method",
            "async_method",
            "nested_function",
            "variable",
            "class_attribute",
        ]
        | None
    ) = None
    keyword: str = Field(default="", max_length=200)

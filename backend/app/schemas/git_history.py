from datetime import UTC, datetime
from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from app.git.branches import BranchList
from app.git.commits import CommitInfo, CommitPage
from app.git.diff import ChangeStatistics
from app.git.diff_parser import DiffHunk

BranchResponse = BranchList
CommitResponse = CommitInfo
CommitListResponse = CommitPage


def as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


UtcTime = Annotated[datetime, AfterValidator(as_utc)]
ChangeType = Literal[
    "added", "modified", "deleted", "renamed", "copied", "type_changed", "unknown"
]


class PageQuery(BaseModel):
    page: int = Field(default=1, ge=1, le=100_000)
    page_size: int = Field(default=20, ge=1, le=100)


class CommitQuery(PageQuery):
    ref: str = Field(default="HEAD", max_length=255)
    keyword: str = Field(default="", max_length=200)
    author: str = Field(default="", max_length=200)
    sha: str | None = Field(default=None, max_length=64)
    since: UtcTime | None = None
    until: UtcTime | None = None

    @model_validator(mode="after")
    def ordered_dates(self) -> Self:
        if self.since and self.until and self.since > self.until:
            raise ValueError("开始时间不能晚于结束时间")
        if "\x00" in self.keyword or "\x00" in self.author:
            raise ValueError("筛选值包含非法字符")
        return self


class ParentsResponse(BaseModel):
    target_commit: str
    parent_shas: tuple[str, ...]
    default_parent_index: int | None
    is_root: bool


class ComparisonCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    compare_mode: Literal["parent", "custom"]
    target_commit: str = Field(min_length=1, max_length=255)
    base_commit: str | None = Field(default=None, min_length=1, max_length=255)
    parent_index: int | None = None

    @model_validator(mode="after")
    def mode_fields(self) -> Self:
        if self.compare_mode == "custom" and (
            not self.base_commit or self.parent_index is not None
        ):
            raise ValueError("自定义比较需要基准版本，不能选择父提交")
        if self.compare_mode == "parent" and self.base_commit is not None:
            raise ValueError("父提交比较不接受自定义基准版本")
        return self


class ComparisonResponse(BaseModel):
    comparison_id: int
    project_id: int
    project_name: str
    base_commit_sha: str | None
    target_commit_sha: str
    base_kind: str
    compare_mode: str
    selected_parent_index: int | None
    status: str
    statistics: ChangeStatistics | None
    analysis_options: dict
    warnings: list[str]
    created_at: UtcTime
    completed_at: UtcTime


class ComparisonPage(BaseModel):
    items: list[ComparisonResponse]
    total: int
    page: int
    page_size: int


class FileQuery(PageQuery):
    keyword: str = Field(default="", max_length=255)
    change_type: ChangeType | None = None
    is_binary: bool | None = None
    sort_by: Literal["path", "additions", "deletions"] = "path"
    sort_order: Literal["asc", "desc"] = "asc"


class ChangedFileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    comparison_id: int
    old_path: str | None
    new_path: str | None
    change_type: ChangeType
    additions: int | None
    deletions: int | None
    is_binary: bool
    old_blob_sha: str | None
    new_blob_sha: str | None
    old_mode: str | None
    new_mode: str | None
    similarity: int | None
    patch_available: bool
    truncated: bool
    warnings: list[str]


class ChangedFileDetail(ChangedFileResponse):
    patch_text: str | None
    hunks: list[DiffHunk]
    hunks_truncated: bool


class ChangedFilePage(BaseModel):
    items: list[ChangedFileResponse]
    total: int
    page: int
    page_size: int

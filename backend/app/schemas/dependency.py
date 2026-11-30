import re
from pathlib import PurePosixPath, PureWindowsPath
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator

from app.analyzer.dependency.types import Kind, Relation, State
from app.schemas.git_history import PageQuery, UtcTime

Side = Literal["base", "target"]
NodeKey = Annotated[str, Field(pattern=r"^[mns]-[a-f0-9]{64}$")]
RELATIONS: tuple[Relation, ...] = ("IMPORT", "CALL", "INHERIT")


class DependencyCreate(BaseModel):
    source_roots: list[str] = Field(
        default_factory=lambda: ["."], min_length=1, max_length=12
    )
    third_party: list[str] = Field(default_factory=list, max_length=100)
    commit_sha: str | None = Field(
        default=None, pattern=r"^(?:[a-f0-9]{40}|[a-f0-9]{64})$"
    )

    @field_validator("source_roots")
    @classmethod
    def roots(cls, values: list[str]) -> list[str]:
        normalized = []
        for value in values:
            path = PurePosixPath(value.replace("\\", "/"))
            if (
                not value.strip()
                or len(value) > 256
                or path.is_absolute()
                or ".." in path.parts
                or PureWindowsPath(value).drive
                or re.search(r"[\x00-\x1f]", value)
            ):
                raise ValueError("源码根目录必须是仓库内的相对路径。")
            normalized.append(path.as_posix())
        return list(dict.fromkeys(normalized))

    @field_validator("third_party")
    @classmethod
    def packages(cls, values: list[str]) -> list[str]:
        if any(len(value) > 128 or not value.isidentifier() for value in values):
            raise ValueError("第三方模块须为顶层 Python 模块名。")
        return list(dict.fromkeys(values))


class GraphQuery(PageQuery):
    side: Side = "target"
    edge_type: Relation | None = None
    node_type: Kind | None = None
    resolution_status: State | None = None
    file_path: str | None = Field(default=None, max_length=255)
    node_key: NodeKey | None = None
    keyword: str | None = Field(default=None, max_length=120)


class ImpactQuery(BaseModel):
    node_key: NodeKey
    side: Side = "target"
    relations: list[Relation] = Field(
        default_factory=lambda: list(RELATIONS), min_length=1, max_length=3
    )
    max_depth: int | None = Field(default=None, ge=1, le=40)
    node_type: Kind | None = None


class PathQuery(BaseModel):
    source_node_key: NodeKey
    target_node_key: NodeKey
    side: Side = "target"
    relations: list[Relation] = Field(
        default_factory=lambda: list(RELATIONS), min_length=1, max_length=3
    )
    max_depth: int | None = Field(default=None, ge=1, le=40)
    max_paths: int = Field(default=1, ge=1, le=30)
    include_candidate: bool = False


class DependencySummary(BaseModel):
    id: int
    structure_analysis_id: int
    comparison_id: int
    project_id: int
    project_name: str
    commit_sha: str
    base_commit_sha: str | None
    status: Literal["completed", "partial"]
    graph_statistics: dict
    analysis_options: dict
    warnings: list[str]
    analyzer_version: str
    created_at: UtcTime
    completed_at: UtcTime

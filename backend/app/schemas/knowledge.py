from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.knowledge.loaders import safe_path
from app.schemas.git_history import PageQuery, UtcTime

SHA = Annotated[str, Field(pattern=r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")]
Label = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
DocumentType = Literal["source_code", "documentation", "config", "analysis"]


class KnowledgeCreate(BaseModel):
    project_id: int = Field(ge=1, le=2**63 - 1)
    name: Label
    description: str | None = Field(default=None, max_length=2000)


class KnowledgeUpdate(BaseModel):
    name: Label | None = None
    description: str | None = Field(default=None, max_length=2000)


class IndexRequest(BaseModel):
    commit_sha: SHA
    files: list[str] = Field(default_factory=list, max_length=100)
    include_analysis: bool = True
    allow_external: bool = False

    @field_validator("files")
    @classmethod
    def file_paths(cls, values: list[str]) -> list[str]:
        if any(len(path) > 1024 or not safe_path(path) for path in values):
            raise ValueError("请选择仓库内允许索引的文件路径。")
        return list(dict.fromkeys(values))


class SearchFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    file_path: str | None = Field(default=None, max_length=1024)
    document_type: DocumentType | None = None
    language: str | None = Field(default=None, max_length=20)
    symbol_type: str | None = Field(default=None, max_length=32)
    source_type: Literal["git", "analysis"] | None = None


class SearchRequest(BaseModel):
    query: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
    ]
    commit_sha: SHA | None = None
    top_k: int | None = Field(default=None, ge=1, le=50)
    min_similarity: float = Field(default=0, ge=-1, le=1)
    filters: SearchFilters = Field(default_factory=SearchFilters)
    allow_external: bool = False


class KnowledgeQuery(PageQuery):
    project_id: int | None = Field(default=None, ge=1, le=2**63 - 1)


class DocumentQuery(PageQuery):
    commit_sha: SHA | None = None
    document_type: DocumentType | None = None
    keyword: str = Field(default="", max_length=200)


class KnowledgeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    name: str
    description: str | None
    status: str
    vector_store_type: str
    embedding_provider: str
    embedding_model: str
    embedding_dimension: int
    embedding_model_version: str
    normalization: str
    collection_name: str
    index_version: str
    default_commit: str | None
    created_at: UtcTime
    updated_at: UtcTime


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    knowledge_base_id: int
    project_id: int
    commit_sha: str
    file_path: str
    document_type: str
    language: str
    content_hash: str
    file_size: int
    chunk_count: int
    index_status: str
    last_indexed_at: UtcTime
    metadata_json: dict


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    knowledge_base_id: int
    project_id: int
    commit_sha: str
    status: str
    total_documents: int
    processed_documents: int
    successful_documents: int
    skipped_documents: int
    failed_documents: int
    total_chunks: int
    embedded_chunks: int
    reused_chunks: int
    progress: int
    cancel_requested: bool
    error_message: str | None
    issues: list[dict]
    created_at: UtcTime
    started_at: UtcTime | None
    completed_at: UtcTime | None

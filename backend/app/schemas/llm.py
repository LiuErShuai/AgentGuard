from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.schemas.git_history import PageQuery, UtcTime
from app.schemas.knowledge import SHA

Id = Annotated[int, Field(ge=1, le=2**63 - 1)]
Slug = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{1,59}$")]
Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20000)
]


class Closed(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Scope(Closed):
    project_id: Id
    commit_sha: SHA | None = None
    comparison_id: Id | None = None
    structure_analysis_id: Id | None = None
    dependency_analysis_id: Id | None = None
    knowledge_base_id: Id | None = None


class HistoryMessage(Closed):
    role: Literal["user", "assistant"]
    content: Text


class ModelOverrides(Closed):
    temperature: float | None = Field(default=None, ge=0, le=2)
    max_tokens: int | None = Field(default=None, ge=32, le=16384)


class ChatRequest(Closed):
    text: Text
    model: str | None = Field(default=None, max_length=128)
    history: list[HistoryMessage] = Field(default_factory=list, max_length=58)
    prompt_id: Slug | None = None
    prompt_version: Id | None = None
    variables: dict[str, str] = Field(default_factory=dict, max_length=12)
    scope: Scope | None = None
    allow_external_context: bool = False
    allow_external_embedding: bool = False
    request_id: UUID | None = None
    overrides: ModelOverrides = Field(default_factory=ModelOverrides)
    tools: list[Slug] = Field(default_factory=list, max_length=10)
    include_context: bool = False

    @model_validator(mode="after")
    def check_scope(self):
        if (self.tools or self.include_context) and (
            not self.scope or not self.allow_external_context
        ):
            raise ValueError("项目工具和上下文需要提供项目范围与外部发送授权。")
        return self


class Evidence(Closed):
    source: str
    reference: str


class CodeExplanation(Closed):
    summary: str
    explanation: str
    related_symbols: list[str]
    evidence: list[Evidence]
    limitations: list[str]


class ChangeSummary(Closed):
    change_type: str
    changed_files: list[str]
    changed_symbols: list[str]
    summary: str
    evidence: list[Evidence]
    limitations: list[str]


class EvidenceBasedAnswer(Closed):
    answer: str
    evidence_items: list[Evidence]
    confidence_level: Literal["low", "medium", "high"]
    limitations: list[str]


class ToolSelectionResult(Closed):
    selected_tools: list[str]
    reasoning_summary: str = Field(description="简短的公开工具选择说明。")
    parameters: dict[str, dict]
    limitations: list[str]


SCHEMAS = {
    schema.__name__: schema
    for schema in (
        CodeExplanation,
        ChangeSummary,
        EvidenceBasedAnswer,
        ToolSelectionResult,
    )
}


class StructuredRequest(ChatRequest):
    output_schema: Literal[
        "CodeExplanation", "ChangeSummary", "EvidenceBasedAnswer", "ToolSelectionResult"
    ]
    method: Literal["json_mode", "function_calling"] = "json_mode"


class UnifiedAnalysisContext(BaseModel):
    project_id: int
    comparison_id: int | None
    structure_analysis_id: int | None
    dependency_analysis_id: int | None
    knowledge_base_id: int | None
    commit_sha: str | None
    changed_files: list[dict] = Field(default_factory=list)
    changed_symbols: list[dict] = Field(default_factory=list)
    git_diff_summary: dict | None = None
    ast_summary: dict | None = None
    dependency_summary: dict | None = None
    retrieved_knowledge: list[dict] = Field(default_factory=list)
    code_coverage: dict | None = None
    evidence_references: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class CallResponse(BaseModel):
    request_id: str
    model: str
    content: str
    structured_data: dict | None = None
    tool_calls: list[dict] = Field(default_factory=list)
    usage: dict | None
    latency_ms: int
    finish_reason: str | None
    estimated_cost: float | None
    status: str = "completed"


class CallQuery(PageQuery):
    project_id: Id | None = None
    status: Literal["running", "completed", "failed", "cancelled"] | None = None


class CallLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    request_id: str
    provider: str
    model: str
    project_id: int | None
    task_id: int | None
    prompt_id: str | None
    prompt_version: int | None
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    estimated_cost: float | None
    latency_ms: int | None
    finish_reason: str | None
    status: str
    error_type: str | None
    error_message: str | None
    created_at: UtcTime

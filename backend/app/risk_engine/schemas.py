from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, model_validator

from app.agents.schemas import Category, RiskNarrative, Severity
from app.schemas.knowledge import SHA
from app.schemas.llm import Closed, Id

DIMENSIONS = ("change", "dependency", "security", "test", "evidence")
DEFAULT_WEIGHTS = dict(zip(DIMENSIONS, (25, 25, 25, 15, 10), strict=True))
Level = Literal["LOW", "MEDIUM", "HIGH"]
ReportFormat = Literal["json", "markdown", "html"]


class AssessmentRequest(Closed):
    workflow_run_id: UUID
    project_id: Id | None = None
    comparison_id: Id | None = None
    commit_sha: SHA | None = None
    allow_ai_explanation: bool = False


class RuleOptions(Closed):
    change_files: int = Field(default=12, ge=1, le=10000)
    change_lines: int = Field(default=250, ge=1, le=1000000)
    change_modules: int = Field(default=6, ge=1, le=10000)
    dependent_nodes: int = Field(default=3, ge=1, le=10000)
    disabled: list[
        Literal["CHANGE-001", "DEP-001", "SEC-001", "TEST-001", "API-001", "DATA-001"]
    ] = Field(default_factory=list, max_length=6)


class ScoringWeights(Closed):
    change: float = Field(default=25, ge=0, le=100)
    dependency: float = Field(default=25, ge=0, le=100)
    security: float = Field(default=25, ge=0, le=100)
    test: float = Field(default=15, ge=0, le=100)
    evidence: float = Field(default=10, ge=0, le=100)

    @model_validator(mode="after")
    def total(self):
        if abs(sum(self.model_dump().values()) - 100) > 0.000001:
            raise ValueError("Risk weights must total 100")
        return self


class RiskEvidence(Closed):
    evidence_id: str
    project_id: Id
    commit_sha: SHA
    source_type: Literal["GIT_DIFF", "AST", "DEPENDENCY", "KNOWLEDGE", "TEST", "SOURCE"]
    source_id: str
    file_path: str | None = None
    symbol_name: str | None = None
    content_summary: str
    metadata: dict = Field(default_factory=dict)


class SeedFinding(Closed):
    title: str
    category: Category
    description: str
    semantic_key: str
    affected_files: list[str] = Field(default_factory=list)
    affected_symbols: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(min_length=1)
    source_agents: list[str] = Field(default_factory=list)
    original_ids: list[str] = Field(default_factory=list)
    rule_ids: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    candidate: bool = False
    original_severity: Severity | None = None
    narrative: RiskNarrative | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class RiskConfidence(Closed):
    score: float
    level: Level
    evidence_count: int
    verified_evidence_count: int
    source_diversity: int
    completeness: float
    limitations: list[str]


class RiskScore(Closed):
    score: float | None
    severity: Severity
    dimensions: dict[str, float | None]
    scoring_version: str
    calculation: list[dict]
    missing_dimensions: list[str]
    policy_version: str
    adjustments: list[str]


class RiskRecommendation(Closed):
    recommendation_id: str
    finding_id: str
    priority: Literal["immediate", "recommended", "verification"]
    action_type: Literal[
        "REVIEW_CHANGE",
        "VERIFY_CONTRACT",
        "CHECK_REGRESSION",
        "SECURITY_REVIEW",
        "CONFIRM_COVERAGE",
    ]
    description: str
    affected_files: list[str]
    related_evidence: list[str]
    verification_steps: list[str]
    limitations: list[str]


class RiskFinding(SeedFinding):
    finding_id: str
    fingerprint: str
    merge_reason: str | None = None
    score: RiskScore
    confidence: RiskConfidence
    explanation: list[str]


class RuleExecution(Closed):
    rule_id: str
    rule_version: str
    matched: bool
    status: Literal["COMPLETED", "UNAVAILABLE", "DISABLED", "FAILED"]
    reason: str
    evidence_refs: list[str]
    elapsed_ms: float


class Relationship(Closed):
    source: str
    target: str
    type: str


class EvidenceGraph(Closed):
    nodes: list[dict]
    edges: list[Relationship]
    truncated: bool = False


class AssessmentResult(Closed):
    scoring: RiskScore
    confidence: RiskConfidence
    findings: list[RiskFinding]
    evidence: list[RiskEvidence]
    rules: list[RuleExecution]
    recommendations: list[RiskRecommendation]
    graph: EvidenceGraph
    change_summary: dict
    affected_modules: list[dict]
    affected_files: list[dict]
    test_impact: dict
    stats: dict
    limitations: list[str]


class AssessmentHeader(Closed):
    id: UUID
    workflow_run_id: UUID
    project_id: int
    project_name: str
    comparison_id: int
    commit_sha: SHA
    score: float | None
    severity: Severity
    confidence: Level
    status: Literal["COMPLETED", "PARTIAL"]
    scoring_version: str
    rule_set_version: str
    created_at: datetime


class AssessmentDetail(AssessmentHeader):
    result: AssessmentResult


class ReportSummary(Closed):
    id: UUID
    assessment_id: UUID
    version: int
    template_version: str
    generated_at: datetime
    formats: list[ReportFormat]


class RiskAnalysisReport(Closed):
    report_id: UUID
    report_version: int
    template_version: str
    generated_at: datetime
    assessment: AssessmentDetail
    executive_summary: str
    prompt_version: int | None = None


class ExplanationChoice(Closed):
    finding_id: str
    evidence_id: str
    emphasis: Literal["evidence", "verify"]


class AIExplanationPlan(Closed):
    choices: list[ExplanationChoice] = Field(max_length=10)


FindingLimit = Annotated[int, Field(ge=1, le=100)]

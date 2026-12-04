from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field

from app.schemas.knowledge import SHA
from app.schemas.llm import ChatRequest, Closed, Id

Specialist = Literal[
    "change_analysis", "code_structure", "dependency_impact", "knowledge", "test_impact"
]
Status = Literal[
    "PENDING", "RUNNING", "PAUSED", "COMPLETED", "PARTIAL", "FAILED", "CANCELLED"
]
Severity = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL", "UNKNOWN"]
Category = Literal[
    "LOGIC_CHANGE",
    "DEPENDENCY_IMPACT",
    "API_CHANGE",
    "DATA_CHANGE",
    "SECURITY_CHANGE",
    "TEST_GAP",
    "CONFIG_CHANGE",
    "UNKNOWN",
]
Short = Annotated[str, Field(min_length=1, max_length=400)]


class WorkflowRequest(Closed):
    project_id: Id
    comparison_id: Id
    commit_sha: SHA | None = None
    structure_analysis_id: Id | None = None
    dependency_analysis_id: Id | None = None
    knowledge_base_id: Id | None = None
    question: str = Field(
        default="概述本次代码变更及潜在影响。", min_length=1, max_length=1000
    )
    agents: list[Specialist] = Field(default_factory=list, max_length=5)
    allow_external_context: Literal[True]
    allow_external_embedding: bool = False
    pause_for_review: bool = False


class ResumeRequest(Closed):
    decision: Literal["approve", "finish_partial", "retry"] = "approve"


class AgentModelRequest(ChatRequest):
    method: Literal["json_mode"] = "json_mode"


class AnalysisPlan(Closed):
    analysis_goal: Short
    required_agents: list[Specialist] = Field(min_length=1, max_length=5)
    priority: Literal["normal", "focused"]
    analysis_scope: list[Short] = Field(max_length=8)
    required_evidence: list[Short] = Field(max_length=12)
    limitations: list[Short] = Field(max_length=8)


class Evidence(Closed):
    evidence_id: str
    project_id: Id
    source_type: Literal["GIT_DIFF", "AST", "DEPENDENCY", "KNOWLEDGE", "TEST", "SOURCE"]
    source_id: str
    file_path: str | None = None
    symbol_name: str | None = None
    commit_sha: SHA
    content_summary: Short
    metadata: dict = Field(default_factory=dict)


class SpecialistResult(Closed):
    evidence_refs: list[str] = Field(
        max_length=50,
        description="Exact IDs from allowed_evidence_ids. No paths or labels.",
    )
    limitations: list[Short] = Field(max_length=10)


class ChangeAnalysisResult(SpecialistResult):
    summary: Short
    change_type: Short
    changed_files: list[Short] = Field(max_length=30)
    changed_symbols: list[Short] = Field(max_length=30)
    key_changes: list[Short] = Field(max_length=12)


class CodeStructureResult(SpecialistResult):
    affected_modules: list[Short] = Field(max_length=30)
    affected_classes: list[Short] = Field(max_length=30)
    affected_functions: list[Short] = Field(max_length=30)
    import_changes: list[Short] = Field(max_length=12)
    call_relationships: list[Short] = Field(max_length=12)


class DependencyImpactResult(SpecialistResult):
    affected_modules: list[Short] = Field(max_length=30)
    direct_dependents: list[Short] = Field(max_length=30)
    transitive_dependents: list[Short] = Field(max_length=30)
    dependency_paths: list[Short] = Field(max_length=12)
    circular_dependencies: list[Short] = Field(max_length=12)
    impact_summary: Short


class KnowledgeResult(SpecialistResult):
    retrieved_documents: list[Short] = Field(max_length=12)
    related_code: list[Short] = Field(max_length=12)
    relevant_rules: list[Short] = Field(max_length=12)
    retrieval_summary: Short


class TestImpactResult(SpecialistResult):
    related_test_files: list[Short] = Field(max_length=30)
    affected_test_cases: list[Short] = Field(max_length=12)
    missing_test_coverage: list[Short] = Field(max_length=12)
    recommended_tests: list[Short] = Field(max_length=12)
    regression_scope: list[Short] = Field(max_length=12)


class CodeFact(Closed):
    kind: Literal["FILE_CHANGED", "RETURN_CHANGED", "IMPORT_ADDED", "CALL_ADDED"]
    evidence_ref: str
    before: Short | None = Field(
        default=None, description="Exact old return expression for RETURN_CHANGED."
    )
    after: Short | None = Field(
        default=None,
        description="Exact new return expression, added import, or added call.",
    )
    sample_input: float | None = Field(
        default=None,
        ge=-1_000_000,
        le=1_000_000,
        description="Optional input for a static one-variable arithmetic example.",
    )


class ScopedInference(Closed):
    statement: Short
    scope: Short
    evidence_refs: list[str] = Field(min_length=1, max_length=6)


class RiskNarrative(Closed):
    facts: list[CodeFact] = Field(min_length=1, max_length=4)
    inferences: list[ScopedInference] = Field(max_length=3)
    unknowns: list[Short] = Field(max_length=5)


class RiskFinding(Closed):
    finding_id: Short
    title: Short
    category: Category
    severity: Severity
    description: Short
    basis: Short
    affected_files: list[Short] = Field(max_length=12)
    affected_symbols: list[Short] = Field(max_length=12)
    evidence_refs: list[str] = Field(
        min_length=1,
        max_length=12,
        description="Exact IDs from the evidence map that support this finding.",
    )
    recommendations: list[Short] = Field(max_length=8)
    limitations: list[Short] = Field(max_length=8)
    narrative: RiskNarrative | None = Field(
        default=None, exclude_if=lambda value: value is None
    )


class ProposedRiskFinding(RiskFinding):
    narrative: RiskNarrative


class RiskResult(Closed):
    findings: list[RiskFinding] = Field(max_length=30)
    limitations: list[Short] = Field(max_length=12)


class ProposedRiskResult(RiskResult):
    findings: list[ProposedRiskFinding] = Field(max_length=30)


class ReviewResult(Closed):
    passed: bool
    quality_level: Literal["adequate", "limited", "insufficient"]
    verified_findings: list[str] = Field(max_length=100)
    rejected_findings: list[str] = Field(max_length=100)
    missing_evidence: list[Short] = Field(max_length=12)
    inconsistencies: list[Short] = Field(max_length=12)
    required_followups: list[Short] = Field(max_length=12)
    summary: Short


class AgentGuardAnalysisReport(Closed):
    workflow_run_id: UUID
    risk_dispositions: dict[
        str,
        Literal[
            "CANDIDATE",
            "INSUFFICIENT_EVIDENCE",
            "REJECTED",
            "VERIFIED",
            "REVIEW_BUDGET_EXCEEDED",
        ],
    ] = Field(default_factory=dict)
    risk_review_reasons: dict[str, str] = Field(default_factory=dict)
    project_id: Id
    comparison_id: Id
    commit_sha: SHA
    overall_status: Status
    analysis_plan: AnalysisPlan | None = None
    specialist_results: dict[Specialist, dict]
    risk_findings: list[RiskFinding]
    review_result: ReviewResult | None = None
    evidence_registry: list[Evidence]
    limitations: list[str]
    recommendations: list[str]

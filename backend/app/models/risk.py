from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.project import utc_now


class RiskAssessmentRecord(Base):
    __tablename__ = "risk_assessments"
    __table_args__ = (
        UniqueConstraint(
            "workflow_run_id", "input_key", name="uq_risk_assessment_input"
        ),
        Index("ix_risk_project_sha_created", "project_id", "commit_sha", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workflow_run_id: Mapped[str] = mapped_column(
        ForeignKey("agent_workflow_runs.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE")
    )
    comparison_id: Mapped[int] = mapped_column(
        ForeignKey("change_comparisons.id", ondelete="CASCADE")
    )
    commit_sha: Mapped[str] = mapped_column(String(64))
    project_name: Mapped[str] = mapped_column(String(100))
    input_key: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16))
    scoring_version: Mapped[str] = mapped_column(String(40))
    rule_set_version: Mapped[str] = mapped_column(String(40))
    score: Mapped[float | None]
    severity: Mapped[str] = mapped_column(String(16))
    confidence: Mapped[str] = mapped_column(String(16))
    result: Mapped[dict] = mapped_column(JSON, deferred=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


def assessment_key():
    return mapped_column(
        ForeignKey("risk_assessments.id", ondelete="CASCADE"), index=True
    )


class RiskFindingRecord(Base):
    __tablename__ = "risk_findings"
    __table_args__ = (
        UniqueConstraint(
            "assessment_id", "fingerprint", name="uq_risk_finding_fingerprint"
        ),
        Index("ix_risk_findings_fingerprint", "fingerprint"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[str] = assessment_key()
    finding_id: Mapped[str] = mapped_column(String(80))
    fingerprint: Mapped[str] = mapped_column(String(64))
    severity: Mapped[str] = mapped_column(String(16))
    finding: Mapped[dict] = mapped_column(JSON)


class RiskRuleExecutionRecord(Base):
    __tablename__ = "risk_rule_executions"
    __table_args__ = (
        UniqueConstraint("assessment_id", "rule_id", name="uq_risk_rule_execution"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[str] = assessment_key()
    rule_id: Mapped[str] = mapped_column(String(32))
    rule_version: Mapped[str] = mapped_column(String(20))
    matched: Mapped[bool]
    status: Mapped[str] = mapped_column(String(16))
    elapsed_ms: Mapped[float]
    data: Mapped[dict] = mapped_column(JSON)


class RiskRecommendationRecord(Base):
    __tablename__ = "risk_recommendations"
    __table_args__ = (
        UniqueConstraint(
            "assessment_id", "recommendation_id", name="uq_risk_recommendation"
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[str] = assessment_key()
    recommendation_id: Mapped[str] = mapped_column(String(80))
    finding_id: Mapped[str] = mapped_column(String(80))
    data: Mapped[dict] = mapped_column(JSON)


class EvidenceRelationshipRecord(Base):
    __tablename__ = "evidence_relationships"
    __table_args__ = (
        UniqueConstraint(
            "assessment_id", "source", "target", "type", name="uq_risk_relationship"
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[str] = assessment_key()
    source: Mapped[str] = mapped_column(String(160))
    target: Mapped[str] = mapped_column(String(160))
    type: Mapped[str] = mapped_column(String(32))


class RiskReportRecord(Base):
    __tablename__ = "risk_reports"
    __table_args__ = (
        UniqueConstraint("assessment_id", "version", name="uq_risk_report_version"),
        UniqueConstraint("assessment_id", "content_key", name="uq_risk_report_content"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    assessment_id: Mapped[str] = assessment_key()
    version: Mapped[int]
    template_version: Mapped[str] = mapped_column(String(40))
    content_key: Mapped[str] = mapped_column(String(64))
    json_body: Mapped[str] = mapped_column(Text, deferred=True)
    markdown_body: Mapped[str] = mapped_column(Text, deferred=True)
    html_body: Mapped[str] = mapped_column(Text, deferred=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class RiskHistoryRecord(Base):
    __tablename__ = "risk_history"
    __table_args__ = (
        UniqueConstraint(
            "assessment_id",
            "previous_id",
            "fingerprint",
            name="uq_risk_history_transition",
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[str] = assessment_key()
    previous_id: Mapped[str] = mapped_column(
        ForeignKey("risk_assessments.id", ondelete="CASCADE"), index=True
    )
    fingerprint: Mapped[str] = mapped_column(String(64))
    transition: Mapped[str] = mapped_column(String(24))
    data: Mapped[dict] = mapped_column(JSON)

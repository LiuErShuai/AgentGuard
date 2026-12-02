from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.project import utc_now


class WorkflowRun(Base):
    __tablename__ = "agent_workflow_runs"
    __table_args__ = (
        Index("ix_agent_workflow_owner_created", "owner_hash", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    owner_hash: Mapped[str] = mapped_column(String(64))
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    comparison_id: Mapped[int] = mapped_column(
        ForeignKey("change_comparisons.id", ondelete="CASCADE")
    )
    commit_sha: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16))
    current_node: Mapped[str | None] = mapped_column(String(48))
    progress: Mapped[int] = mapped_column(default=0)
    scope: Mapped[dict] = mapped_column(JSON)
    report: Mapped[dict | None] = mapped_column(JSON)
    error_code: Mapped[str | None] = mapped_column(String(64))
    started_at: Mapped[datetime | None] = mapped_column(DateTime)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


def workflow_key():
    return mapped_column(
        ForeignKey("agent_workflow_runs.id", ondelete="CASCADE"), index=True
    )


class AgentExecution(Base):
    __tablename__ = "agent_execution_logs"
    __table_args__ = (
        UniqueConstraint(
            "run_id", "agent_name", "attempt", name="uq_agent_execution_attempt"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[str] = workflow_key()
    agent_name: Mapped[str] = mapped_column(String(48))
    attempt: Mapped[int]
    status: Mapped[str] = mapped_column(String(16))
    prompt_id: Mapped[str] = mapped_column(String(60))
    prompt_version: Mapped[int]
    model: Mapped[str | None] = mapped_column(String(128))
    request_id: Mapped[str | None] = mapped_column(String(36))
    usage: Mapped[dict | None] = mapped_column(JSON)
    tools: Mapped[list] = mapped_column(JSON)
    result: Mapped[dict | None] = mapped_column(JSON)
    error_code: Mapped[str | None] = mapped_column(String(64))
    duration_ms: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class AgentFinding(Base):
    __tablename__ = "agent_findings"
    __table_args__ = (
        UniqueConstraint("run_id", "finding_id", name="uq_workflow_finding"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[str] = workflow_key()
    finding_id: Mapped[str] = mapped_column(String(80))
    finding: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class WorkflowEvidence(Base):
    __tablename__ = "workflow_evidence"
    __table_args__ = (
        UniqueConstraint("run_id", "evidence_id", name="uq_workflow_evidence"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[str] = workflow_key()
    evidence_id: Mapped[str] = mapped_column(String(80))
    evidence: Mapped[dict] = mapped_column(JSON)


class WorkflowEvent(Base):
    __tablename__ = "workflow_events"
    __table_args__ = (Index("ix_workflow_event_cursor", "run_id", "id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[str] = mapped_column(
        ForeignKey("agent_workflow_runs.id", ondelete="CASCADE")
    )
    event_type: Mapped[str] = mapped_column(String(48))
    node_name: Mapped[str | None] = mapped_column(String(48))
    agent_name: Mapped[str | None] = mapped_column(String(48))
    status: Mapped[str] = mapped_column(String(16))
    progress: Mapped[int]
    message: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

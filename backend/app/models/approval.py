from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.project import utc_now


class ApprovalRequest(Base):
    __tablename__ = "approval_requests"
    __table_args__ = (
        Index("ix_approval_project_status", "project_id", "status", "expires_at"),
        UniqueConstraint(
            "report_id", "operation", "version", name="uq_approval_report_version"
        ),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    project_id: Mapped[int]
    comparison_id: Mapped[int]
    workflow_run_id: Mapped[str] = mapped_column(String(36))
    assessment_id: Mapped[str] = mapped_column(String(36))
    report_id: Mapped[str] = mapped_column(String(36))
    report_version: Mapped[int]
    report_hash: Mapped[str] = mapped_column(String(64))
    commit_sha: Mapped[str] = mapped_column(String(64))
    requested_by: Mapped[str] = mapped_column(String(64))
    operation: Mapped[str] = mapped_column(String(40))
    risk: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(20))
    version: Mapped[int]
    replaces: Mapped[str | None] = mapped_column(String(36), unique=True)
    policy: Mapped[dict] = mapped_column(JSON)
    snapshot: Mapped[dict] = mapped_column(JSON, deferred=True)
    checkpoint_status: Mapped[str] = mapped_column(String(24), default="PENDING")
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


def approval_key():
    return mapped_column(ForeignKey("approval_requests.id"), index=True)


class ApprovalStep(Base):
    __tablename__ = "approval_steps"
    __table_args__ = (
        UniqueConstraint("approval_id", "ordinal", name="uq_approval_step"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    approval_id: Mapped[str] = approval_key()
    ordinal: Mapped[int]
    required: Mapped[int]
    status: Mapped[str] = mapped_column(String(20))


class ApprovalAssignment(Base):
    __tablename__ = "approval_assignments"
    __table_args__ = (
        UniqueConstraint("approval_id", "reviewer_id", name="uq_approval_assignment"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    approval_id: Mapped[str] = approval_key()
    step_id: Mapped[int] = mapped_column(ForeignKey("approval_steps.id"))
    reviewer_id: Mapped[str] = mapped_column(String(64))
    active: Mapped[bool]


class ApprovalDecision(Base):
    __tablename__ = "approval_decisions"
    __table_args__ = (
        UniqueConstraint(
            "approval_id", "actor_id", "subject", name="uq_approval_actor_subject"
        ),
        UniqueConstraint(
            "approval_id", "reviewer_id", "subject", name="uq_approval_reviewer_subject"
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    approval_id: Mapped[str] = approval_key()
    step_id: Mapped[int] = mapped_column(ForeignKey("approval_steps.id"))
    actor_id: Mapped[str] = mapped_column(String(64))
    reviewer_id: Mapped[str] = mapped_column(String(64))
    subject: Mapped[str] = mapped_column(String(100))
    decision: Mapped[str] = mapped_column(String(40))
    data: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class ApprovalPolicy(Base):
    __tablename__ = "approval_policies"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "risk", "version", name="uq_approval_policy_version"
        ),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    project_id: Mapped[int] = mapped_column(index=True)
    risk: Mapped[str] = mapped_column(String(16))
    enabled: Mapped[bool]
    version: Mapped[int]
    options: Mapped[dict] = mapped_column(JSON)


class ApprovalRevision(Base):
    __tablename__ = "approval_revisions"
    id: Mapped[int] = mapped_column(primary_key=True)
    approval_id: Mapped[str] = approval_key()
    decision_id: Mapped[int] = mapped_column(
        ForeignKey("approval_decisions.id"), unique=True
    )
    requested_by: Mapped[str] = mapped_column(String(64))
    data: Mapped[dict] = mapped_column(JSON)
    successor_id: Mapped[str | None] = mapped_column(String(36))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class ApprovalDelegation(Base):
    __tablename__ = "approval_delegations"
    id: Mapped[int] = mapped_column(primary_key=True)
    approval_id: Mapped[str] = approval_key()
    project_id: Mapped[int] = mapped_column(index=True)
    reviewer_id: Mapped[str] = mapped_column(String(64))
    delegate_id: Mapped[str] = mapped_column(String(64))
    starts_at: Mapped[datetime] = mapped_column(DateTime)
    ends_at: Mapped[datetime] = mapped_column(DateTime)
    revoked: Mapped[bool] = mapped_column(default=False)


class ApprovalAudit(Base):
    __tablename__ = "approval_audit_logs"
    __table_args__ = (Index("ix_approval_audit_project_cursor", "project_id", "id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    approval_id: Mapped[str | None] = mapped_column(String(36), index=True)
    project_id: Mapped[int] = mapped_column(index=True)
    actor_id: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(48))
    previous_status: Mapped[str | None] = mapped_column(String(20))
    status: Mapped[str | None] = mapped_column(String(20))
    request_id: Mapped[str] = mapped_column(String(36))
    data: Mapped[dict] = mapped_column(JSON)
    previous_hash: Mapped[str] = mapped_column(String(64))
    event_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class ApprovalNotification(Base):
    __tablename__ = "user_notifications"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "approval_id",
            "kind",
            "event_key",
            name="uq_approval_notification",
        ),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    approval_id: Mapped[str] = approval_key()
    user_id: Mapped[str] = mapped_column(String(64), index=True)
    kind: Mapped[str] = mapped_column(String(48))
    event_key: Mapped[str] = mapped_column(String(80))
    seen: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

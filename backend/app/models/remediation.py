from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.project import utc_now


class RemediationSession(Base):
    __tablename__ = "remediation_sessions"
    __table_args__ = (
        Index("ix_remediation_project_created", "project_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    report_id: Mapped[str] = mapped_column(String(36))
    assessment_id: Mapped[str] = mapped_column(String(36))
    source_approval_id: Mapped[str] = mapped_column(String(36))
    project_id: Mapped[int]
    commit_sha: Mapped[str] = mapped_column(String(64))
    requested_by: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(36))
    source: Mapped[dict] = mapped_column(JSON)
    current: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class RemediationVersion(Base):
    __tablename__ = "remediation_versions"
    __table_args__ = (
        UniqueConstraint(
            "session_id", "kind", "version", name="uq_remediation_version"
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("remediation_sessions.id"), index=True
    )
    kind: Mapped[str] = mapped_column(String(24))
    version: Mapped[int]
    digest: Mapped[str] = mapped_column(String(64))
    payload: Mapped[dict] = mapped_column(JSON)
    text: Mapped[str | None] = mapped_column(Text, deferred=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class RemediationEvent(Base):
    __tablename__ = "remediation_events"
    __table_args__ = (Index("ix_remediation_events_cursor", "session_id", "id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("remediation_sessions.id"))
    actor: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(48))
    status: Mapped[str] = mapped_column(String(36))
    data: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

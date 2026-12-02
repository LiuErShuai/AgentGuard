from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.project import utc_now


class ReportCatalog(Base):
    __tablename__ = "report_catalog"
    __table_args__ = (
        UniqueConstraint("group_id", "version", name="uq_report_group_version"),
        Index(
            "ix_report_project_type_date", "project_id", "report_type", "generated_at"
        ),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    group_id: Mapped[str] = mapped_column(String(64), index=True)
    task_id: Mapped[str] = mapped_column(String(36), unique=True)
    project_id: Mapped[int]
    comparison_id: Mapped[int]
    base_commit: Mapped[str | None] = mapped_column(String(64))
    target_commit: Mapped[str] = mapped_column(String(64))
    report_type: Mapped[str] = mapped_column(String(40))
    source_id: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(140))
    version: Mapped[int]
    schema_version: Mapped[str] = mapped_column(String(12))
    completeness: Mapped[str] = mapped_column(String(16))
    generated_by: Mapped[str] = mapped_column(String(64))
    owner_hash: Mapped[str] = mapped_column(String(64))
    content_hash: Mapped[str] = mapped_column(String(64))
    snapshot: Mapped[str] = mapped_column(Text, deferred=True)
    limitations: Mapped[list] = mapped_column(JSON)
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class ReportArtifact(Base):
    __tablename__ = "report_artifacts"
    __table_args__ = (
        UniqueConstraint("report_id", "format", name="uq_report_artifact_format"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[str] = mapped_column(ForeignKey("report_catalog.id"), index=True)
    format: Mapped[str] = mapped_column(String(12))
    digest: Mapped[str] = mapped_column(String(64))
    size: Mapped[int]
    renderer_version: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

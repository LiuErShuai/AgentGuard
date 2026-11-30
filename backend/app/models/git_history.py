from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.project import utc_now


class CommitRecord(Base):
    __tablename__ = "commits"
    __table_args__ = (
        UniqueConstraint("project_id", "sha", name="uq_commits_project_sha"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE")
    )
    sha: Mapped[str] = mapped_column(String(64))
    summary: Mapped[str] = mapped_column(Text)
    message: Mapped[str] = mapped_column(Text)
    author_name: Mapped[str] = mapped_column(Text)
    author_email: Mapped[str] = mapped_column(Text)
    authored_at: Mapped[datetime] = mapped_column(DateTime)
    committer_name: Mapped[str] = mapped_column(Text)
    committed_at: Mapped[datetime] = mapped_column(DateTime)
    parent_shas: Mapped[list[str]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class ComparisonRecord(Base):
    __tablename__ = "change_comparisons"
    __table_args__ = (
        Index("ix_comparisons_project_created", "project_id", "created_at"),
        Index("ix_comparisons_created", "created_at"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE")
    )
    base_commit_sha: Mapped[str | None] = mapped_column(String(64))
    target_commit_sha: Mapped[str] = mapped_column(String(64))
    base_kind: Mapped[str] = mapped_column(String(16))
    compare_mode: Mapped[str] = mapped_column(String(16))
    selected_parent_index: Mapped[int | None]
    status: Mapped[str] = mapped_column(String(16))
    statistics: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    analysis_options: Mapped[dict[str, Any]] = mapped_column(JSON)
    warnings: Mapped[list[str]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    completed_at: Mapped[datetime] = mapped_column(DateTime)


class ChangeFileRecord(Base):
    __tablename__ = "change_files"
    __table_args__ = (
        Index("ix_change_files_comparison", "comparison_id"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    comparison_id: Mapped[int] = mapped_column(
        ForeignKey("change_comparisons.id", ondelete="CASCADE")
    )
    old_path: Mapped[str | None] = mapped_column(Text)
    new_path: Mapped[str | None] = mapped_column(Text)
    change_type: Mapped[str] = mapped_column(String(20))
    additions: Mapped[int | None]
    deletions: Mapped[int | None]
    is_binary: Mapped[bool]
    old_blob_sha: Mapped[str | None] = mapped_column(String(64))
    new_blob_sha: Mapped[str | None] = mapped_column(String(64))
    old_mode: Mapped[str | None] = mapped_column(String(6))
    new_mode: Mapped[str | None] = mapped_column(String(6))
    similarity: Mapped[int | None]
    patch_text: Mapped[str | None] = mapped_column(Text, deferred=True)
    patch_available: Mapped[bool]
    truncated: Mapped[bool]
    warnings: Mapped[list[str]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.project import utc_now


class StructureAnalysisRecord(Base):
    __tablename__ = "structure_analyses"
    __table_args__ = (
        Index("ix_structure_comparison_created", "comparison_id", "created_at"),
        Index("ix_structure_created", "created_at"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    comparison_id: Mapped[int] = mapped_column(
        ForeignKey("change_comparisons.id", ondelete="CASCADE")
    )
    status: Mapped[str] = mapped_column(String(16))
    analyzer_version: Mapped[str] = mapped_column(String(40))
    parser_version: Mapped[str] = mapped_column(String(40))
    analysis_options: Mapped[dict[str, Any]] = mapped_column(JSON)
    statistics: Mapped[dict[str, Any]] = mapped_column(JSON)
    file_results: Mapped[list[dict[str, Any]]] = mapped_column(JSON, deferred=True)
    warnings: Mapped[list[str]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    completed_at: Mapped[datetime] = mapped_column(DateTime)


class CodeSymbolRecord(Base):
    __tablename__ = "code_symbols"
    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "commit_sha",
            "symbol_key",
            "analyzer_version",
            "parser_version",
            name="uq_code_symbol_version",
        ),
        Index(
            "ix_symbols_project_commit_file", "project_id", "commit_sha", "file_path"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE")
    )
    commit_sha: Mapped[str] = mapped_column(String(64))
    file_path: Mapped[str] = mapped_column(Text)
    symbol_key: Mapped[str] = mapped_column(Text)
    qualified_name: Mapped[str] = mapped_column(Text)
    symbol_type: Mapped[str] = mapped_column(String(32))
    analyzer_version: Mapped[str] = mapped_column(String(40))
    parser_version: Mapped[str] = mapped_column(String(40))
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class SymbolChangeRecord(Base):
    __tablename__ = "symbol_changes"
    __table_args__ = (
        Index(
            "ix_symbol_changes_analysis_file", "structure_analysis_id", "change_file_id"
        ),
        Index("ix_symbol_changes_file", "change_file_id"),
        Index("ix_symbol_changes_old", "old_symbol_id"),
        Index("ix_symbol_changes_new", "new_symbol_id"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    structure_analysis_id: Mapped[int] = mapped_column(
        ForeignKey("structure_analyses.id", ondelete="CASCADE")
    )
    change_file_id: Mapped[int] = mapped_column(
        ForeignKey("change_files.id", ondelete="CASCADE")
    )
    old_symbol_id: Mapped[int | None] = mapped_column(
        ForeignKey("code_symbols.id", ondelete="CASCADE")
    )
    new_symbol_id: Mapped[int | None] = mapped_column(
        ForeignKey("code_symbols.id", ondelete="CASCADE")
    )
    change_type: Mapped[str] = mapped_column(String(16))
    symbol_type: Mapped[str] = mapped_column(String(32))
    matching_method: Mapped[str] = mapped_column(String(40))
    matching_confidence: Mapped[str] = mapped_column(String(16))
    details: Mapped[dict[str, Any]] = mapped_column(JSON)
    evidence: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    warnings: Mapped[list[str]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

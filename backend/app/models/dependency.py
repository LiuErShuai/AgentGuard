from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.project import utc_now


class DependencyAnalysisRecord(Base):
    __tablename__ = "dependency_analyses"
    __table_args__ = (
        Index("ix_dependency_structure_created", "structure_analysis_id", "id"),
        Index("ix_dependency_comparison", "comparison_id"),
        Index("ix_dependency_project_commit", "project_id", "commit_sha"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    structure_analysis_id: Mapped[int] = mapped_column(
        ForeignKey("structure_analyses.id", ondelete="CASCADE")
    )
    comparison_id: Mapped[int] = mapped_column(
        ForeignKey("change_comparisons.id", ondelete="CASCADE")
    )
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE")
    )
    commit_sha: Mapped[str] = mapped_column(String(64))
    base_commit_sha: Mapped[str | None] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16))
    graph_statistics: Mapped[dict] = mapped_column(JSON)
    analysis_options: Mapped[dict] = mapped_column(JSON)
    warnings: Mapped[list] = mapped_column(JSON)
    analyzer_version: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    completed_at: Mapped[datetime] = mapped_column(DateTime)


class DependencyNodeRecord(Base):
    __tablename__ = "dependency_nodes"
    __table_args__ = (
        UniqueConstraint(
            "analysis_id", "side", "node_key", name="uq_dependency_node_key"
        ),
        Index(
            "ix_dependency_node_filters",
            "analysis_id",
            "side",
            "node_type",
            "file_path",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("dependency_analyses.id", ondelete="CASCADE")
    )
    side: Mapped[str] = mapped_column(String(8))
    node_key: Mapped[str] = mapped_column(String(66))
    node_type: Mapped[str] = mapped_column(String(16))
    name: Mapped[str] = mapped_column(Text)
    qualified_name: Mapped[str] = mapped_column(Text)
    file_path: Mapped[str | None] = mapped_column(Text)
    module_name: Mapped[str | None] = mapped_column(Text)
    symbol_key: Mapped[str | None] = mapped_column(Text)
    commit_sha: Mapped[str] = mapped_column(String(64))
    metadata_json: Mapped[dict] = mapped_column(JSON)


class DependencyEdgeRecord(Base):
    __tablename__ = "dependency_edges"
    __table_args__ = (
        Index(
            "ix_dependency_edge_filters",
            "analysis_id",
            "side",
            "edge_type",
            "resolution_status",
        ),
        Index("ix_dependency_edge_source", "source_node_id"),
        Index("ix_dependency_edge_target", "target_node_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("dependency_analyses.id", ondelete="CASCADE")
    )
    side: Mapped[str] = mapped_column(String(8))
    source_node_id: Mapped[int] = mapped_column(
        ForeignKey("dependency_nodes.id", ondelete="CASCADE")
    )
    target_node_id: Mapped[int | None] = mapped_column(
        ForeignKey("dependency_nodes.id", ondelete="CASCADE")
    )
    edge_type: Mapped[str] = mapped_column(String(16))
    resolution_status: Mapped[str] = mapped_column(String(16))
    confidence_level: Mapped[str] = mapped_column(String(8))
    source_file: Mapped[str] = mapped_column(Text)
    line_number: Mapped[int]
    evidence_json: Mapped[dict] = mapped_column(JSON)
    metadata_json: Mapped[dict] = mapped_column(JSON)


class ImpactResultRecord(Base):
    __tablename__ = "impact_results"
    __table_args__ = (
        Index("ix_impact_analysis_kind", "analysis_id", "impact_type", "id"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("dependency_analyses.id", ondelete="CASCADE")
    )
    target_node_key: Mapped[str | None] = mapped_column(String(66))
    impact_type: Mapped[str] = mapped_column(String(16))
    side: Mapped[str | None] = mapped_column(String(8))
    impact_depth: Mapped[int]
    result_json: Mapped[dict] = mapped_column(JSON, deferred=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

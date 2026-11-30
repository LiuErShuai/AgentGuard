from datetime import datetime

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.project import utc_now


class KnowledgeBase(Base):
    __tablename__ = "knowledge_bases"
    __table_args__ = (
        Index("ix_knowledge_project", "project_id", "id"),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE")
    )
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="empty")
    vector_store_type: Mapped[str] = mapped_column(String(16), default="chroma")
    embedding_provider: Mapped[str] = mapped_column(String(24))
    embedding_model: Mapped[str] = mapped_column(String(128))
    embedding_dimension: Mapped[int]
    embedding_model_version: Mapped[str] = mapped_column(String(80))
    normalization: Mapped[str] = mapped_column(String(16), default="l2")
    profile_key: Mapped[str] = mapped_column(String(64))
    collection_name: Mapped[str] = mapped_column(String(63), unique=True)
    index_version: Mapped[str] = mapped_column(String(32))
    default_commit: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now, onupdate=utc_now
    )


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"
    __table_args__ = (
        UniqueConstraint(
            "knowledge_base_id",
            "commit_sha",
            "file_path",
            name="uq_knowledge_document_source",
        ),
        Index(
            "ix_knowledge_document_commit",
            "knowledge_base_id",
            "commit_sha",
            "document_type",
        ),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    knowledge_base_id: Mapped[int] = mapped_column(
        ForeignKey("knowledge_bases.id", ondelete="CASCADE")
    )
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE")
    )
    commit_sha: Mapped[str] = mapped_column(String(64))
    file_path: Mapped[str] = mapped_column(Text)
    document_type: Mapped[str] = mapped_column(String(24))
    language: Mapped[str] = mapped_column(String(20))
    content_hash: Mapped[str] = mapped_column(String(64))
    file_size: Mapped[int]
    chunk_count: Mapped[int]
    index_status: Mapped[str] = mapped_column(String(16))
    last_indexed_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    metadata_json: Mapped[dict] = mapped_column(JSON)
    chunk_ids: Mapped[list] = mapped_column(JSON, deferred=True)


class KnowledgeIndexJob(Base):
    __tablename__ = "knowledge_index_jobs"
    __table_args__ = (
        Index("ix_knowledge_job_history", "knowledge_base_id", "id"),
        Index(
            "uq_knowledge_active_job",
            "knowledge_base_id",
            unique=True,
            sqlite_where=text("status IN ('pending', 'running')"),
        ),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    knowledge_base_id: Mapped[int] = mapped_column(
        ForeignKey("knowledge_bases.id", ondelete="CASCADE")
    )
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE")
    )
    commit_sha: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16), default="pending")
    options: Mapped[dict] = mapped_column(JSON)
    total_documents: Mapped[int] = mapped_column(default=0)
    processed_documents: Mapped[int] = mapped_column(default=0)
    successful_documents: Mapped[int] = mapped_column(default=0)
    skipped_documents: Mapped[int] = mapped_column(default=0)
    failed_documents: Mapped[int] = mapped_column(default=0)
    total_chunks: Mapped[int] = mapped_column(default=0)
    embedded_chunks: Mapped[int] = mapped_column(default=0)
    reused_chunks: Mapped[int] = mapped_column(default=0)
    progress: Mapped[int] = mapped_column(default=0)
    cancel_requested: Mapped[bool] = mapped_column(default=False)
    error_message: Mapped[str | None] = mapped_column(Text)
    issues: Mapped[list] = mapped_column(JSON, default=list)
    journal: Mapped[list] = mapped_column(JSON, default=list, deferred=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    started_at: Mapped[datetime | None] = mapped_column(DateTime)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)

"""persist project knowledge

Revision ID: 0005_project_knowledge
Revises: 0004_dependency_analysis
"""

import sqlalchemy as sa

from alembic import op

revision = "0005_project_knowledge"
down_revision = "0004_dependency_analysis"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "knowledge_bases",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("vector_store_type", sa.String(length=16), nullable=False),
        sa.Column("embedding_provider", sa.String(length=24), nullable=False),
        sa.Column("embedding_model", sa.String(length=128), nullable=False),
        sa.Column("embedding_dimension", sa.Integer(), nullable=False),
        sa.Column("embedding_model_version", sa.String(length=80), nullable=False),
        sa.Column("normalization", sa.String(length=16), nullable=False),
        sa.Column("profile_key", sa.String(length=64), nullable=False),
        sa.Column("collection_name", sa.String(length=63), nullable=False),
        sa.Column("index_version", sa.String(length=32), nullable=False),
        sa.Column("default_commit", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("collection_name"),
        sqlite_autoincrement=True,
    )
    op.create_index(
        "ix_knowledge_project", "knowledge_bases", ["project_id", "id"], unique=False
    )
    op.create_table(
        "knowledge_documents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("knowledge_base_id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("commit_sha", sa.String(length=64), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("document_type", sa.String(length=24), nullable=False),
        sa.Column("language", sa.String(length=20), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("chunk_count", sa.Integer(), nullable=False),
        sa.Column("index_status", sa.String(length=16), nullable=False),
        sa.Column("last_indexed_at", sa.DateTime(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("chunk_ids", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(
            ["knowledge_base_id"], ["knowledge_bases.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "knowledge_base_id",
            "commit_sha",
            "file_path",
            name="uq_knowledge_document_source",
        ),
        sqlite_autoincrement=True,
    )
    op.create_index(
        "ix_knowledge_document_commit",
        "knowledge_documents",
        ["knowledge_base_id", "commit_sha", "document_type"],
        unique=False,
    )
    op.create_table(
        "knowledge_index_jobs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("knowledge_base_id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("commit_sha", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("options", sa.JSON(), nullable=False),
        sa.Column("total_documents", sa.Integer(), nullable=False),
        sa.Column("processed_documents", sa.Integer(), nullable=False),
        sa.Column("successful_documents", sa.Integer(), nullable=False),
        sa.Column("skipped_documents", sa.Integer(), nullable=False),
        sa.Column("failed_documents", sa.Integer(), nullable=False),
        sa.Column("total_chunks", sa.Integer(), nullable=False),
        sa.Column("embedded_chunks", sa.Integer(), nullable=False),
        sa.Column("reused_chunks", sa.Integer(), nullable=False),
        sa.Column("progress", sa.Integer(), nullable=False),
        sa.Column("cancel_requested", sa.Boolean(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("issues", sa.JSON(), nullable=False),
        sa.Column("journal", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(
            ["knowledge_base_id"], ["knowledge_bases.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sqlite_autoincrement=True,
    )
    op.create_index(
        "ix_knowledge_job_history",
        "knowledge_index_jobs",
        ["knowledge_base_id", "id"],
        unique=False,
    )
    op.create_index(
        "uq_knowledge_active_job",
        "knowledge_index_jobs",
        ["knowledge_base_id"],
        unique=True,
        sqlite_where=sa.text("status IN ('pending', 'running')"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_knowledge_active_job",
        table_name="knowledge_index_jobs",
        sqlite_where=sa.text("status IN ('pending', 'running')"),
    )
    op.drop_index("ix_knowledge_job_history", table_name="knowledge_index_jobs")
    op.drop_table("knowledge_index_jobs")
    op.drop_index("ix_knowledge_document_commit", table_name="knowledge_documents")
    op.drop_table("knowledge_documents")
    op.drop_index("ix_knowledge_project", table_name="knowledge_bases")
    op.drop_table("knowledge_bases")

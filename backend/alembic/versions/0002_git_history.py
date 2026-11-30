"""Persist read Git commits and version comparisons."""

import sqlalchemy as sa

from alembic import op

revision = "0002_git_history"
down_revision = "0001_projects"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "commits",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "project_id",
            sa.Integer(),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("sha", sa.String(64), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("author_name", sa.Text(), nullable=False),
        sa.Column("author_email", sa.Text(), nullable=False),
        sa.Column("authored_at", sa.DateTime(), nullable=False),
        sa.Column("committer_name", sa.Text(), nullable=False),
        sa.Column("committed_at", sa.DateTime(), nullable=False),
        sa.Column("parent_shas", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("project_id", "sha", name="uq_commits_project_sha"),
    )
    op.create_table(
        "change_comparisons",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "project_id",
            sa.Integer(),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("base_commit_sha", sa.String(64)),
        sa.Column("target_commit_sha", sa.String(64), nullable=False),
        sa.Column("base_kind", sa.String(16), nullable=False),
        sa.Column("compare_mode", sa.String(16), nullable=False),
        sa.Column("selected_parent_index", sa.Integer()),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("statistics", sa.JSON()),
        sa.Column("analysis_options", sa.JSON(), nullable=False),
        sa.Column("warnings", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_index(
        "ix_comparisons_project_created",
        "change_comparisons",
        ["project_id", "created_at"],
    )
    op.create_index("ix_comparisons_created", "change_comparisons", ["created_at"])
    op.create_table(
        "change_files",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "comparison_id",
            sa.Integer(),
            sa.ForeignKey("change_comparisons.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("old_path", sa.Text()),
        sa.Column("new_path", sa.Text()),
        sa.Column("change_type", sa.String(20), nullable=False),
        sa.Column("additions", sa.Integer()),
        sa.Column("deletions", sa.Integer()),
        sa.Column("is_binary", sa.Boolean(), nullable=False),
        sa.Column("old_blob_sha", sa.String(64)),
        sa.Column("new_blob_sha", sa.String(64)),
        sa.Column("old_mode", sa.String(6)),
        sa.Column("new_mode", sa.String(6)),
        sa.Column("similarity", sa.Integer()),
        sa.Column("patch_text", sa.Text()),
        sa.Column("patch_available", sa.Boolean(), nullable=False),
        sa.Column("truncated", sa.Boolean(), nullable=False),
        sa.Column("warnings", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_index("ix_change_files_comparison", "change_files", ["comparison_id"])


def downgrade() -> None:
    op.drop_table("change_files")
    op.drop_table("change_comparisons")
    op.drop_table("commits")

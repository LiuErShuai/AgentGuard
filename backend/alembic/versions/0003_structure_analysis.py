"""Persist Python structure analyses and versioned symbols."""

import sqlalchemy as sa

from alembic import op

revision = "0003_structure_analysis"
down_revision = "0002_git_history"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "structure_analyses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "comparison_id",
            sa.Integer(),
            sa.ForeignKey("change_comparisons.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("analyzer_version", sa.String(40), nullable=False),
        sa.Column("parser_version", sa.String(40), nullable=False),
        sa.Column("analysis_options", sa.JSON(), nullable=False),
        sa.Column("statistics", sa.JSON(), nullable=False),
        sa.Column("file_results", sa.JSON(), nullable=False),
        sa.Column("warnings", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_index(
        "ix_structure_comparison_created",
        "structure_analyses",
        ["comparison_id", "created_at"],
    )
    op.create_index("ix_structure_created", "structure_analyses", ["created_at"])
    op.create_table(
        "code_symbols",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "project_id",
            sa.Integer(),
            sa.ForeignKey("projects.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("commit_sha", sa.String(64), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("symbol_key", sa.Text(), nullable=False),
        sa.Column("qualified_name", sa.Text(), nullable=False),
        sa.Column("symbol_type", sa.String(32), nullable=False),
        sa.Column("analyzer_version", sa.String(40), nullable=False),
        sa.Column("parser_version", sa.String(40), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "project_id",
            "commit_sha",
            "symbol_key",
            "analyzer_version",
            "parser_version",
            name="uq_code_symbol_version",
        ),
    )
    op.create_index(
        "ix_symbols_project_commit_file",
        "code_symbols",
        ["project_id", "commit_sha", "file_path"],
    )
    op.create_table(
        "symbol_changes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "structure_analysis_id",
            sa.Integer(),
            sa.ForeignKey("structure_analyses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "change_file_id",
            sa.Integer(),
            sa.ForeignKey("change_files.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "old_symbol_id",
            sa.Integer(),
            sa.ForeignKey("code_symbols.id", ondelete="CASCADE"),
        ),
        sa.Column(
            "new_symbol_id",
            sa.Integer(),
            sa.ForeignKey("code_symbols.id", ondelete="CASCADE"),
        ),
        sa.Column("change_type", sa.String(16), nullable=False),
        sa.Column("symbol_type", sa.String(32), nullable=False),
        sa.Column("matching_method", sa.String(40), nullable=False),
        sa.Column("matching_confidence", sa.String(16), nullable=False),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.Column("warnings", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_index(
        "ix_symbol_changes_analysis_file",
        "symbol_changes",
        ["structure_analysis_id", "change_file_id"],
    )
    for name, column in (
        ("file", "change_file_id"),
        ("old", "old_symbol_id"),
        ("new", "new_symbol_id"),
    ):
        op.create_index(f"ix_symbol_changes_{name}", "symbol_changes", [column])


def downgrade() -> None:
    op.drop_table("symbol_changes")
    op.drop_table("code_symbols")
    op.drop_table("structure_analyses")

"""persist dependency analysis

Revision ID: 0004_dependency_analysis
Revises: 0003_structure_analysis
"""

import sqlalchemy as sa

from alembic import op

revision = "0004_dependency_analysis"
down_revision = "0003_structure_analysis"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "dependency_analyses",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("structure_analysis_id", sa.Integer(), nullable=False),
        sa.Column("comparison_id", sa.Integer(), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("commit_sha", sa.String(length=64), nullable=False),
        sa.Column("base_commit_sha", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("graph_statistics", sa.JSON(), nullable=False),
        sa.Column("analysis_options", sa.JSON(), nullable=False),
        sa.Column("warnings", sa.JSON(), nullable=False),
        sa.Column("analyzer_version", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["comparison_id"], ["change_comparisons.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["structure_analysis_id"], ["structure_analyses.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sqlite_autoincrement=True,
    )
    op.create_index(
        "ix_dependency_comparison",
        "dependency_analyses",
        ["comparison_id"],
        unique=False,
    )
    op.create_index(
        "ix_dependency_project_commit",
        "dependency_analyses",
        ["project_id", "commit_sha"],
        unique=False,
    )
    op.create_index(
        "ix_dependency_structure_created",
        "dependency_analyses",
        ["structure_analysis_id", "id"],
        unique=False,
    )
    op.create_table(
        "dependency_nodes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("analysis_id", sa.Integer(), nullable=False),
        sa.Column("side", sa.String(length=8), nullable=False),
        sa.Column("node_key", sa.String(length=66), nullable=False),
        sa.Column("node_type", sa.String(length=16), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("qualified_name", sa.Text(), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=True),
        sa.Column("module_name", sa.Text(), nullable=True),
        sa.Column("symbol_key", sa.Text(), nullable=True),
        sa.Column("commit_sha", sa.String(length=64), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(
            ["analysis_id"], ["dependency_analyses.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "analysis_id", "side", "node_key", name="uq_dependency_node_key"
        ),
    )
    op.create_index(
        "ix_dependency_node_filters",
        "dependency_nodes",
        ["analysis_id", "side", "node_type", "file_path"],
        unique=False,
    )
    op.create_table(
        "impact_results",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("analysis_id", sa.Integer(), nullable=False),
        sa.Column("target_node_key", sa.String(length=66), nullable=True),
        sa.Column("impact_type", sa.String(length=16), nullable=False),
        sa.Column("side", sa.String(length=8), nullable=True),
        sa.Column("impact_depth", sa.Integer(), nullable=False),
        sa.Column("result_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["analysis_id"], ["dependency_analyses.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sqlite_autoincrement=True,
    )
    op.create_index(
        "ix_impact_analysis_kind",
        "impact_results",
        ["analysis_id", "impact_type", "id"],
        unique=False,
    )
    op.create_table(
        "dependency_edges",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("analysis_id", sa.Integer(), nullable=False),
        sa.Column("side", sa.String(length=8), nullable=False),
        sa.Column("source_node_id", sa.Integer(), nullable=False),
        sa.Column("target_node_id", sa.Integer(), nullable=True),
        sa.Column("edge_type", sa.String(length=16), nullable=False),
        sa.Column("resolution_status", sa.String(length=16), nullable=False),
        sa.Column("confidence_level", sa.String(length=8), nullable=False),
        sa.Column("source_file", sa.Text(), nullable=False),
        sa.Column("line_number", sa.Integer(), nullable=False),
        sa.Column("evidence_json", sa.JSON(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(
            ["analysis_id"], ["dependency_analyses.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["source_node_id"], ["dependency_nodes.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["target_node_id"], ["dependency_nodes.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_dependency_edge_filters",
        "dependency_edges",
        ["analysis_id", "side", "edge_type", "resolution_status"],
        unique=False,
    )
    op.create_index(
        "ix_dependency_edge_source",
        "dependency_edges",
        ["source_node_id"],
        unique=False,
    )
    op.create_index(
        "ix_dependency_edge_target",
        "dependency_edges",
        ["target_node_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_dependency_edge_target", table_name="dependency_edges")
    op.drop_index("ix_dependency_edge_source", table_name="dependency_edges")
    op.drop_index("ix_dependency_edge_filters", table_name="dependency_edges")
    op.drop_table("dependency_edges")
    op.drop_index("ix_impact_analysis_kind", table_name="impact_results")
    op.drop_table("impact_results")
    op.drop_index("ix_dependency_node_filters", table_name="dependency_nodes")
    op.drop_table("dependency_nodes")
    op.drop_index("ix_dependency_structure_created", table_name="dependency_analyses")
    op.drop_index("ix_dependency_project_commit", table_name="dependency_analyses")
    op.drop_index("ix_dependency_comparison", table_name="dependency_analyses")
    op.drop_table("dependency_analyses")

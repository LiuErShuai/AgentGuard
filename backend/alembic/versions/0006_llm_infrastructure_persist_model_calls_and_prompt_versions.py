"""persist model calls and prompt versions

Revision ID: 0006_llm_infrastructure
Revises: 0005_project_knowledge
"""

import sqlalchemy as sa

from alembic import op
from app.llm.prompts import template_rows

revision = "0006_llm_infrastructure"
down_revision = "0005_project_knowledge"
branch_labels = None
depends_on = None


def upgrade() -> None:
    prompt_table = op.create_table(
        "prompt_templates",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("prompt_id", sa.String(length=60), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("system_template", sa.Text(), nullable=False),
        sa.Column("user_template", sa.Text(), nullable=False),
        sa.Column("input_variables", sa.JSON(), nullable=False),
        sa.Column("output_schema", sa.String(length=60), nullable=True),
        sa.Column("model_parameters", sa.JSON(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("prompt_id", "version", name="uq_prompt_version"),
    )
    op.bulk_insert(prompt_table, template_rows())
    op.create_table(
        "llm_call_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("request_id", sa.String(length=36), nullable=False),
        sa.Column("provider", sa.String(length=20), nullable=False),
        sa.Column("model", sa.String(length=128), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=True),
        sa.Column("task_id", sa.Integer(), nullable=True),
        sa.Column("prompt_id", sa.String(length=60), nullable=True),
        sa.Column("prompt_version", sa.Integer(), nullable=True),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("total_tokens", sa.Integer(), nullable=True),
        sa.Column("usage", sa.JSON(), nullable=True),
        sa.Column("estimated_cost", sa.Double(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("finish_reason", sa.String(length=40), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("error_type", sa.String(length=60), nullable=True),
        sa.Column("error_message", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("request_id"),
        sqlite_autoincrement=True,
    )
    op.create_index(
        "ix_llm_call_created", "llm_call_logs", ["created_at"], unique=False
    )
    op.create_index(
        "ix_llm_call_project_created",
        "llm_call_logs",
        ["project_id", "created_at"],
        unique=False,
    )
    op.create_table(
        "tool_execution_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("request_id", sa.String(length=36), nullable=False),
        sa.Column("tool_call_id", sa.String(length=100), nullable=False),
        sa.Column("tool_name", sa.String(length=80), nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=True),
        sa.Column("permission", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=False),
        sa.Column("error_type", sa.String(length=60), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["request_id"], ["llm_call_logs.request_id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_tool_execution_call",
        "tool_execution_logs",
        ["request_id", "id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_tool_execution_call", table_name="tool_execution_logs")
    op.drop_table("tool_execution_logs")
    op.drop_index("ix_llm_call_project_created", table_name="llm_call_logs")
    op.drop_index("ix_llm_call_created", table_name="llm_call_logs")
    op.drop_table("llm_call_logs")
    op.drop_table("prompt_templates")

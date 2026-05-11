"""initial tables

Revision ID: 000
Revises: 
Create Date: 2025-05-11

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


revision = "000"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # documents
    op.create_table(
        "documents",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("filename", sa.String(500), nullable=False),
        sa.Column("file_type", sa.String(20), nullable=False),
        sa.Column("file_size", sa.Integer, nullable=False),
        sa.Column("file_path", sa.String(1000), nullable=True),
        sa.Column("content", sa.Text, nullable=True),
        sa.Column("char_count", sa.Integer, default=0),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("idx_documents_created_at", "documents", ["created_at"])

    # proofread_tasks
    op.create_table(
        "proofread_tasks",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("document_id", UUID(as_uuid=True), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("enabled_plugins", sa.JSON, nullable=True),
        sa.Column("plugin_config", sa.JSON, nullable=True),
        sa.Column("progress", sa.Float, default=0.0),
        sa.Column("total_issues", sa.Integer, default=0),
        sa.Column("error_count", sa.Integer, default=0),
        sa.Column("warning_count", sa.Integer, default=0),
        sa.Column("celery_task_id", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text, nullable=True),
    )
    op.create_index("idx_tasks_status", "proofread_tasks", ["status"])
    op.create_index("idx_tasks_created_at", "proofread_tasks", ["created_at"])
    op.create_index("idx_tasks_document_id", "proofread_tasks", ["document_id"])

    # proofread_issues
    op.create_table(
        "proofread_issues",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("task_id", UUID(as_uuid=True), sa.ForeignKey("proofread_tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("position_start", sa.Integer, nullable=True),
        sa.Column("position_end", sa.Integer, nullable=True),
        sa.Column("line_number", sa.Integer, nullable=True),
        sa.Column("context", sa.Text, nullable=True),
        sa.Column("original_text", sa.Text, nullable=False),
        sa.Column("suggested_text", sa.Text, nullable=True),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("rule_id", sa.String(100), nullable=True),
        sa.Column("plugin_name", sa.String(100), nullable=False),
        sa.Column("confidence", sa.Float, default=1.0),
        sa.Column("action", sa.String(20), nullable=False),
        sa.Column("user_comment", sa.Text, nullable=True),
        sa.Column("edited_text", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("idx_issues_task_id", "proofread_issues", ["task_id"])
    op.create_index("idx_issues_category", "proofread_issues", ["category"])
    op.create_index("idx_issues_severity", "proofread_issues", ["severity"])
    op.create_index("idx_issues_action", "proofread_issues", ["action"])

    # plugin_configs
    op.create_table(
        "plugin_configs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("plugin_name", sa.String(100), unique=True, nullable=False),
        sa.Column("display_name", sa.String(200), nullable=False),
        sa.Column("enabled", sa.Boolean, default=True),
        sa.Column("priority", sa.Integer, default=0),
        sa.Column("config", sa.JSON, nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade():
    op.drop_table("plugin_configs")
    op.drop_table("proofread_issues")
    op.drop_table("proofread_tasks")
    op.drop_table("documents")

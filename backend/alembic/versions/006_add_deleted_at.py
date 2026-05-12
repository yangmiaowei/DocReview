"""add deleted_at for soft delete

Revision ID: 006
Revises: 005
Create Date: 2025-05-12

"""
from alembic import op
import sqlalchemy as sa


revision = "006"
down_revision = "005"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "proofread_tasks",
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True, comment="软删除时间"),
    )
    op.create_index("idx_tasks_deleted_at", "proofread_tasks", ["deleted_at"])


def downgrade():
    op.drop_index("idx_tasks_deleted_at", table_name="proofread_tasks")
    op.drop_column("proofread_tasks", "deleted_at")

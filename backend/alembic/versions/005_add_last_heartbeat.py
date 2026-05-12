"""add last_heartbeat field

Revision ID: 005
Revises: 004
Create Date: 2025-05-12

"""
from alembic import op
import sqlalchemy as sa


revision = "005"
down_revision = "004"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "proofread_tasks",
        sa.Column("last_heartbeat", sa.DateTime(timezone=True), nullable=True, comment="最后心跳时间"),
    )


def downgrade():
    op.drop_column("proofread_tasks", "last_heartbeat")

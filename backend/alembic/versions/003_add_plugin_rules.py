"""add plugin rules tables - replaced by 004

Revision ID: 003_add_plugin_rules
Revises: 002_fix_issueaction_enum
Create Date: 2025-05-08

注意：此迁移已被 004 替代，共享表设计改为独立表设计

"""
from alembic import op


revision = "003"
down_revision = "002"
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass

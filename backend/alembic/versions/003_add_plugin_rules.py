"""add plugin rules tables

Revision ID: 003_add_plugin_rules
Revises: 002_fix_issueaction_enum
Create Date: 2025-05-08

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "003_add_plugin_rules"
down_revision = "002_fix_issueaction_enum"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "plugin_rules",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("plugin_name", sa.String(100), nullable=False, comment="插件名称"),
        sa.Column("rule_type", sa.String(50), nullable=False, comment="规则类型"),
        sa.Column("pattern", sa.Text, nullable=False, comment="匹配模式/原文"),
        sa.Column("replacement", sa.Text, nullable=True, comment="替换文本/建议"),
        sa.Column("description", sa.Text, nullable=True, comment="规则描述"),
        sa.Column("severity", sa.String(20), default="warning", comment="严重程度"),
        sa.Column("confidence", sa.Float, default=0.8, comment="置信度"),
        sa.Column("category", sa.String(50), nullable=True, comment="分类"),
        sa.Column("metadata", sa.JSON, nullable=True, comment="扩展字段"),
        sa.Column("enabled", sa.Boolean, default=True, comment="是否启用"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("idx_plugin_rules_plugin", "plugin_rules", ["plugin_name"])
    op.create_index("idx_plugin_rules_type", "plugin_rules", ["rule_type"])
    op.create_index("idx_plugin_rules_enabled", "plugin_rules", ["enabled"])

    op.create_table(
        "plugin_prompts",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("plugin_name", sa.String(100), unique=True, nullable=False, comment="插件名称"),
        sa.Column("system_prompt", sa.Text, nullable=False, comment="系统提示词"),
        sa.Column("description", sa.Text, nullable=True, comment="提示词描述"),
        sa.Column("version", sa.String(20), nullable=True, comment="版本号"),
        sa.Column("enabled", sa.Boolean, default=True, comment="是否启用"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    op.create_table(
        "sensitive_words",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("word", sa.String(500), nullable=False, comment="敏感词"),
        sa.Column("category", sa.String(50), nullable=False, comment="类别"),
        sa.Column("severity", sa.String(20), default="error", comment="严重程度"),
        sa.Column("source", sa.String(100), nullable=True, comment="来源"),
        sa.Column("enabled", sa.Boolean, default=True, comment="是否启用"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("idx_sensitive_words_word", "sensitive_words", ["word"])
    op.create_index("idx_sensitive_words_category", "sensitive_words", ["category"])
    op.create_index("idx_sensitive_words_enabled", "sensitive_words", ["enabled"])


def downgrade():
    op.drop_table("sensitive_words")
    op.drop_table("plugin_prompts")
    op.drop_table("plugin_rules")

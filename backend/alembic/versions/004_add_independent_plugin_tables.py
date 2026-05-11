"""add independent plugin tables

Revision ID: 004_add_independent_plugin_tables
Revises: 003_add_plugin_rules
Create Date: 2025-05-08

"""
from alembic import op
import sqlalchemy as sa


revision = "004"
down_revision = "003"
branch_labels = None
depends_on = None


def upgrade():
    # typo_rules
    op.create_table(
        "typo_rules",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("rule_type", sa.String(50), nullable=False, comment="规则类型"),
        sa.Column("pattern", sa.Text, nullable=False, comment="匹配模式"),
        sa.Column("replacement", sa.Text, nullable=True, comment="替换文本"),
        sa.Column("description", sa.Text, nullable=True, comment="规则描述"),
        sa.Column("severity", sa.String(20), default="warning", comment="严重程度"),
        sa.Column("confidence", sa.Float, default=0.8, comment="置信度"),
        sa.Column("enabled", sa.Boolean, default=True, comment="是否启用"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("idx_typo_rules_type", "typo_rules", ["rule_type"])
    op.create_index("idx_typo_rules_enabled", "typo_rules", ["enabled"])

    # political_rules
    op.create_table(
        "political_rules",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("rule_type", sa.String(50), nullable=False, comment="规则类型"),
        sa.Column("pattern", sa.Text, nullable=False, comment="匹配模式"),
        sa.Column("replacement", sa.Text, nullable=True, comment="替换文本"),
        sa.Column("description", sa.Text, nullable=True, comment="规则描述"),
        sa.Column("severity", sa.String(20), default="warning", comment="严重程度"),
        sa.Column("confidence", sa.Float, default=0.8, comment="置信度"),
        sa.Column("enabled", sa.Boolean, default=True, comment="是否启用"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("idx_political_rules_type", "political_rules", ["rule_type"])
    op.create_index("idx_political_rules_enabled", "political_rules", ["enabled"])

    # political_prompts
    op.create_table(
        "political_prompts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("system_prompt", sa.Text, nullable=False, comment="系统提示词"),
        sa.Column("description", sa.Text, nullable=True, comment="提示词描述"),
        sa.Column("version", sa.String(20), nullable=True, comment="版本号"),
        sa.Column("enabled", sa.Boolean, default=True, comment="是否启用"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # grammar_rules
    op.create_table(
        "grammar_rules",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("rule_type", sa.String(50), nullable=False, comment="规则类型"),
        sa.Column("pattern", sa.Text, nullable=False, comment="匹配模式"),
        sa.Column("replacement", sa.Text, nullable=True, comment="替换文本"),
        sa.Column("description", sa.Text, nullable=True, comment="规则描述"),
        sa.Column("confidence", sa.Float, default=0.8, comment="置信度"),
        sa.Column("enabled", sa.Boolean, default=True, comment="是否启用"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("idx_grammar_rules_type", "grammar_rules", ["rule_type"])
    op.create_index("idx_grammar_rules_enabled", "grammar_rules", ["enabled"])

    # punctuation_rules
    op.create_table(
        "punctuation_rules",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("rule_type", sa.String(50), nullable=False, comment="规则类型"),
        sa.Column("pattern", sa.Text, nullable=False, comment="英文标点"),
        sa.Column("replacement", sa.Text, nullable=True, comment="中文标点"),
        sa.Column("description", sa.Text, nullable=True, comment="规则描述"),
        sa.Column("enabled", sa.Boolean, default=True, comment="是否启用"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("idx_punctuation_rules_type", "punctuation_rules", ["rule_type"])
    op.create_index("idx_punctuation_rules_enabled", "punctuation_rules", ["enabled"])

    # collocation_rules
    op.create_table(
        "collocation_rules",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("rule_type", sa.String(50), nullable=False, comment="规则类型"),
        sa.Column("pattern", sa.Text, nullable=False, comment="错误搭配"),
        sa.Column("replacement", sa.Text, nullable=True, comment="正确搭配"),
        sa.Column("description", sa.Text, nullable=True, comment="规则描述"),
        sa.Column("confidence", sa.Float, default=0.9, comment="置信度"),
        sa.Column("enabled", sa.Boolean, default=True, comment="是否启用"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index("idx_collocation_rules_type", "collocation_rules", ["rule_type"])
    op.create_index("idx_collocation_rules_enabled", "collocation_rules", ["enabled"])

    # collocation_prompts
    op.create_table(
        "collocation_prompts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("system_prompt", sa.Text, nullable=False, comment="系统提示词"),
        sa.Column("description", sa.Text, nullable=True, comment="提示词描述"),
        sa.Column("version", sa.String(20), nullable=True, comment="版本号"),
        sa.Column("enabled", sa.Boolean, default=True, comment="是否启用"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # ideology_prompts
    op.create_table(
        "ideology_prompts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("system_prompt", sa.Text, nullable=False, comment="系统提示词"),
        sa.Column("description", sa.Text, nullable=True, comment="提示词描述"),
        sa.Column("version", sa.String(20), nullable=True, comment="版本号"),
        sa.Column("enabled", sa.Boolean, default=True, comment="是否启用"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # knowledge_prompts
    op.create_table(
        "knowledge_prompts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("system_prompt", sa.Text, nullable=False, comment="系统提示词"),
        sa.Column("description", sa.Text, nullable=True, comment="提示词描述"),
        sa.Column("version", sa.String(20), nullable=True, comment="版本号"),
        sa.Column("enabled", sa.Boolean, default=True, comment="是否启用"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # sensitive_words
    op.create_table(
        "sensitive_words",
        sa.Column("id", sa.String(36), primary_key=True),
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
    op.drop_table("knowledge_prompts")
    op.drop_table("ideology_prompts")
    op.drop_table("collocation_prompts")
    op.drop_table("collocation_rules")
    op.drop_table("punctuation_rules")
    op.drop_table("grammar_rules")
    op.drop_table("political_prompts")
    op.drop_table("political_rules")
    op.drop_table("typo_rules")

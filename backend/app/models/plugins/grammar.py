"""
语法检查插件规则模型
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Float, Boolean, DateTime, Index

from app.core.database import Base


class GrammarRule(Base):
    """语法检查规则表"""
    __tablename__ = "grammar_rules"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    rule_type = Column(String(50), nullable=False, comment="规则类型: word_order/incomplete/collocation")
    pattern = Column(Text, nullable=False, comment="匹配模式")
    replacement = Column(Text, nullable=True, comment="替换文本/建议")
    description = Column(Text, nullable=True, comment="规则描述")
    confidence = Column(Float, default=0.8, comment="置信度")
    enabled = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        Index("idx_grammar_rules_type", "rule_type"),
        Index("idx_grammar_rules_enabled", "enabled"),
    )

"""
字词纠错插件规则模型
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Float, Boolean, DateTime, Index

from app.core.database import Base


class TypoRule(Base):
    """字词纠错规则表"""
    __tablename__ = "typo_rules"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    rule_type = Column(String(50), nullable=False, comment="规则类型: typo_dict/de_pattern/repeat_whitelist")
    pattern = Column(Text, nullable=False, comment="匹配模式/原文")
    replacement = Column(Text, nullable=True, comment="替换文本/建议")
    description = Column(Text, nullable=True, comment="规则描述")
    severity = Column(String(20), default="warning", comment="严重程度")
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
        Index("idx_typo_rules_type", "rule_type"),
        Index("idx_typo_rules_enabled", "enabled"),
    )

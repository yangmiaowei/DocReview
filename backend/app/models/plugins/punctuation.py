"""
标点规范插件规则模型
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Boolean, DateTime, Index

from app.core.database import Base


class PunctuationRule(Base):
    """标点规范规则表"""
    __tablename__ = "punctuation_rules"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    rule_type = Column(String(50), nullable=False, comment="规则类型: en_cn_mapping")
    pattern = Column(Text, nullable=False, comment="英文标点")
    replacement = Column(Text, nullable=True, comment="中文标点")
    description = Column(Text, nullable=True, comment="规则描述")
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
        Index("idx_punctuation_rules_type", "rule_type"),
        Index("idx_punctuation_rules_enabled", "enabled"),
    )

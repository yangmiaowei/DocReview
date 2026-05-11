"""
政治差错检测插件规则模型
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Float, Boolean, DateTime, Index

from app.core.database import Base


class PoliticalRule(Base):
    """政治差错规则表"""
    __tablename__ = "political_rules"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    rule_type = Column(String(50), nullable=False, comment="规则类型: political_rule/institution_name")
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
        Index("idx_political_rules_type", "rule_type"),
        Index("idx_political_rules_enabled", "enabled"),
    )


class PoliticalPrompt(Base):
    """政治差错系统提示词表"""
    __tablename__ = "political_prompts"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    system_prompt = Column(Text, nullable=False, comment="系统提示词")
    description = Column(Text, nullable=True, comment="提示词描述")
    version = Column(String(20), nullable=True, comment="版本号")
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

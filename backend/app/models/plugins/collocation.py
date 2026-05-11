"""
固定搭配插件规则模型
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Float, Boolean, DateTime, Index

from app.core.database import Base


class CollocationRule(Base):
    """固定搭配规则表"""
    __tablename__ = "collocation_rules"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    rule_type = Column(String(50), nullable=False, comment="规则类型: collocation_error")
    pattern = Column(Text, nullable=False, comment="错误搭配")
    replacement = Column(Text, nullable=True, comment="正确搭配")
    description = Column(Text, nullable=True, comment="规则描述")
    confidence = Column(Float, default=0.9, comment="置信度")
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
        Index("idx_collocation_rules_type", "rule_type"),
        Index("idx_collocation_rules_enabled", "enabled"),
    )


class CollocationPrompt(Base):
    """固定搭配系统提示词表"""
    __tablename__ = "collocation_prompts"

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

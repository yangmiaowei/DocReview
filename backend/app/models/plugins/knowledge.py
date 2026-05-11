"""
知识错误识别插件模型
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Boolean, DateTime

from app.core.database import Base


class KnowledgePrompt(Base):
    """知识错误识别系统提示词表"""
    __tablename__ = "knowledge_prompts"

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

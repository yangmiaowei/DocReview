"""
敏感词过滤插件模型
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Boolean, DateTime, Index

from app.core.database import Base


class SensitiveWord(Base):
    """敏感词表"""
    __tablename__ = "sensitive_words"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    word = Column(String(500), nullable=False, comment="敏感词")
    category = Column(String(50), nullable=False, comment="类别: political/violence/pornography/advertising/prohibited")
    severity = Column(String(20), default="error", comment="严重程度")
    source = Column(String(100), nullable=True, comment="来源")
    enabled = Column(Boolean, default=True, comment="是否启用")
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    __table_args__ = (
        Index("idx_sensitive_words_word", "word"),
        Index("idx_sensitive_words_category", "category"),
        Index("idx_sensitive_words_enabled", "enabled"),
    )

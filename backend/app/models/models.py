"""
数据库模型定义
"""
import uuid
from datetime import datetime, timezone
from enum import Enum as PyEnum

from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    Float,
    DateTime,
    Enum,
    JSON,
    ForeignKey,
    Boolean,
    Index,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class TaskStatus(str, PyEnum):
    """校对任务状态机"""
    PENDING = "pending"          # 待处理
    PROCESSING = "processing"    # 校对中
    COMPLETED = "completed"      # 已完成
    CONFIRMED = "confirmed"      # 已确认
    FAILED = "failed"            # 失败


class IssueSeverity(str, PyEnum):
    """问题严重程度"""
    ERROR = "error"              # 错误 - 必须修改
    WARNING = "warning"          # 警告 - 建议修改
    INFO = "info"                # 信息 - 可选修改
    SUGGESTION = "suggestion"    # 建议 - 风格优化


class IssueCategory(str, PyEnum):
    """问题分类"""
    # 传统校对
    TYPO = "typo"                        # 字词纠错
    GRAMMAR = "grammar"                  # 语法检查
    WORD_ORDER = "word_order"            # 语序调整
    PUNCTUATION = "punctuation"          # 标点规范
    SENSITIVE_WORD = "sensitive_word"    # 敏感词
    # AI 校对
    KNOWLEDGE = "knowledge"              # 知识错误
    COLLOCATION = "collocation"          # 固定搭配
    POLITICAL = "political"              # 政治差错
    IDEOLOGY = "ideology"                # 意识形态


class IssueAction(str, PyEnum):
    """用户对建议的操作"""
    PENDING = "pending"          # 待处理
    ACCEPTED = "accepted"        # 采纳
    IGNORED = "ignored"          # 忽略
    FALSE_POSITIVE = "false_positive"  # 误报
    EDITED = "edited"            # 已编辑


class Document(Base):
    """文档模型"""
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    filename = Column(String(500), nullable=False, comment="原始文件名")
    file_type = Column(String(20), nullable=False, comment="文件类型: docx/pdf/txt/md")
    file_size = Column(Integer, nullable=False, comment="文件大小(字节)")
    file_path = Column(String(1000), nullable=True, comment="文件存储路径")
    content = Column(Text, nullable=True, comment="文档纯文本内容")
    char_count = Column(Integer, default=0, comment="字符数")
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # 关联
    tasks = relationship("ProofreadTask", back_populates="document", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_documents_created_at", "created_at"),
    )


class ProofreadTask(Base):
    """校对任务模型"""
    __tablename__ = "proofread_tasks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(
        UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    status = Column(
        Enum(TaskStatus), default=TaskStatus.PENDING, nullable=False, comment="任务状态"
    )
    # 校对配置
    enabled_plugins = Column(JSON, nullable=True, comment="启用的插件列表")
    plugin_config = Column(JSON, nullable=True, comment="插件配置参数")

    # 进度与结果
    progress = Column(Float, default=0.0, comment="校对进度 0-100")
    total_issues = Column(Integer, default=0, comment="发现问题总数")
    error_count = Column(Integer, default=0, comment="错误数")
    warning_count = Column(Integer, default=0, comment="警告数")

    # Celery 任务 ID
    celery_task_id = Column(String(255), nullable=True, comment="Celery 任务ID")

    # 时间戳
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    started_at = Column(DateTime(timezone=True), nullable=True, comment="开始时间")
    completed_at = Column(DateTime(timezone=True), nullable=True, comment="完成时间")
    error_message = Column(Text, nullable=True, comment="错误信息")

    # 关联
    document = relationship("Document", back_populates="tasks")
    issues = relationship("ProofreadIssue", back_populates="task", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_tasks_status", "status"),
        Index("idx_tasks_created_at", "created_at"),
        Index("idx_tasks_document_id", "document_id"),
    )


class ProofreadIssue(Base):
    """校对问题模型"""
    __tablename__ = "proofread_issues"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(
        UUID(as_uuid=True), ForeignKey("proofread_tasks.id", ondelete="CASCADE"), nullable=False
    )

    # 问题定位
    category = Column(
        Enum(IssueCategory), nullable=False, comment="问题分类"
    )
    severity = Column(
        Enum(IssueSeverity), nullable=False, comment="严重程度"
    )
    position_start = Column(Integer, nullable=True, comment="问题起始位置(字符偏移)")
    position_end = Column(Integer, nullable=True, comment="问题结束位置(字符偏移)")
    line_number = Column(Integer, nullable=True, comment="行号")
    context = Column(Text, nullable=True, comment="问题上下文")

    # 问题详情
    original_text = Column(Text, nullable=False, comment="原始文本")
    suggested_text = Column(Text, nullable=True, comment="建议修改文本")
    description = Column(Text, nullable=False, comment="问题描述")
    rule_id = Column(String(100), nullable=True, comment="触发规则ID")
    plugin_name = Column(String(100), nullable=False, comment="检测插件名称")
    confidence = Column(Float, default=1.0, comment="置信度 0-1")

    # 用户操作
    action = Column(
        Enum(IssueAction), default=IssueAction.PENDING, nullable=False, comment="用户操作"
    )
    user_comment = Column(Text, nullable=True, comment="用户备注")
    edited_text = Column(Text, nullable=True, comment="用户编辑后的文本")

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # 关联
    task = relationship("ProofreadTask", back_populates="issues")

    __table_args__ = (
        Index("idx_issues_task_id", "task_id"),
        Index("idx_issues_category", "category"),
        Index("idx_issues_severity", "severity"),
        Index("idx_issues_action", "action"),
    )


class PluginConfig(Base):
    """插件配置持久化"""
    __tablename__ = "plugin_configs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plugin_name = Column(String(100), unique=True, nullable=False, comment="插件名称")
    display_name = Column(String(200), nullable=False, comment="显示名称")
    enabled = Column(Boolean, default=True, comment="是否启用")
    priority = Column(Integer, default=0, comment="执行优先级(越小越先)")
    config = Column(JSON, nullable=True, comment="插件配置参数")
    description = Column(Text, nullable=True, comment="插件描述")
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class PluginRule(Base):
    """插件规则表 - 存储各类检测规则"""
    __tablename__ = "plugin_rules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plugin_name = Column(String(100), nullable=False, comment="插件名称")
    rule_type = Column(String(50), nullable=False, comment="规则类型")
    pattern = Column(Text, nullable=False, comment="匹配模式/原文")
    replacement = Column(Text, nullable=True, comment="替换文本/建议")
    description = Column(Text, nullable=True, comment="规则描述")
    severity = Column(String(20), default="warning", comment="严重程度")
    confidence = Column(Float, default=0.8, comment="置信度")
    category = Column(String(50), nullable=True, comment="分类(如敏感词类别)")
    metadata = Column(JSON, nullable=True, comment="扩展字段")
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
        Index("idx_plugin_rules_plugin", "plugin_name"),
        Index("idx_plugin_rules_type", "rule_type"),
        Index("idx_plugin_rules_enabled", "enabled"),
    )


class PluginPrompt(Base):
    """插件系统提示词表"""
    __tablename__ = "plugin_prompts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plugin_name = Column(String(100), unique=True, nullable=False, comment="插件名称")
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


class SensitiveWord(Base):
    """敏感词表"""
    __tablename__ = "sensitive_words"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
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

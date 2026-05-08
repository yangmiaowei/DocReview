"""
Pydantic Schema 定义
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.models import (
    TaskStatus,
    IssueSeverity,
    IssueCategory,
    IssueAction,
)


# ==================== 文档 ====================

class DocumentUploadResponse(BaseModel):
    """文档上传响应"""
    id: UUID
    filename: str
    file_type: str
    file_size: int
    char_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentDetail(DocumentUploadResponse):
    """文档详情"""
    content: Optional[str] = None


# ==================== 校对任务 ====================

class TaskCreateRequest(BaseModel):
    """创建校对任务请求"""
    document_id: UUID = Field(..., description="文档ID")
    enabled_plugins: Optional[list[str]] = Field(
        None, description="启用的插件列表，为空则使用全部启用插件"
    )
    plugin_config: Optional[dict] = Field(
        None, description="插件配置参数"
    )


class TaskCreateFromTextRequest(BaseModel):
    """直接文本校对请求"""
    text: str = Field(..., min_length=1, max_length=100000, description="待校对文本")
    enabled_plugins: Optional[list[str]] = Field(
        None, description="启用的插件列表"
    )
    plugin_config: Optional[dict] = Field(
        None, description="插件配置参数"
    )


class TaskResponse(BaseModel):
    """校对任务响应"""
    id: UUID
    document_id: UUID
    status: TaskStatus
    enabled_plugins: Optional[list[str]] = None
    progress: float
    total_issues: int
    error_count: int
    warning_count: int
    celery_task_id: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None

    model_config = {"from_attributes": True}


class TaskDetailResponse(TaskResponse):
    """校对任务详情（含问题列表）"""
    document_content: Optional[str] = None
    issues: list["IssueResponse"] = []


class TaskListResponse(BaseModel):
    """校对任务列表响应"""
    total: int
    items: list[TaskResponse]


# ==================== 校对问题 ====================

class IssueResponse(BaseModel):
    """校对问题响应"""
    id: UUID
    task_id: UUID
    category: IssueCategory
    severity: IssueSeverity
    position_start: Optional[int] = None
    position_end: Optional[int] = None
    line_number: Optional[int] = None
    context: Optional[str] = None
    original_text: str
    suggested_text: Optional[str] = None
    description: str
    rule_id: Optional[str] = None
    plugin_name: str
    confidence: float
    action: IssueAction
    user_comment: Optional[str] = None
    edited_text: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class IssueActionRequest(BaseModel):
    """问题操作请求"""
    action: IssueAction = Field(..., description="操作类型")
    comment: Optional[str] = Field(None, description="用户备注")


class IssueEditRequest(BaseModel):
    """问题编辑请求"""
    edited_text: str = Field(..., min_length=1, description="用户编辑后的文本")


class IssueBatchActionRequest(BaseModel):
    """批量问题操作请求"""
    issue_ids: list[UUID] = Field(..., description="问题ID列表")
    action: IssueAction = Field(..., description="操作类型")
    comment: Optional[str] = Field(None, description="用户备注")


# ==================== 插件配置 ====================

class PluginConfigResponse(BaseModel):
    """插件配置响应"""
    plugin_name: str
    display_name: str
    enabled: bool
    priority: int
    config: Optional[dict] = None
    description: Optional[str] = None

    model_config = {"from_attributes": True}


class PluginConfigUpdateRequest(BaseModel):
    """插件配置更新请求"""
    enabled: Optional[bool] = None
    priority: Optional[int] = None
    config: Optional[dict] = None


class PluginListResponse(BaseModel):
    """插件列表响应"""
    plugins: list[PluginConfigResponse]


# ==================== 规则管理 ====================

class PluginRuleCreate(BaseModel):
    """创建规则请求"""
    plugin_name: str = Field(..., description="插件名称")
    rule_type: str = Field(..., description="规则类型")
    pattern: str = Field(..., description="匹配模式/原文")
    replacement: Optional[str] = Field(None, description="替换文本/建议")
    description: Optional[str] = Field(None, description="规则描述")
    severity: str = Field("warning", description="严重程度")
    confidence: float = Field(0.8, ge=0.0, le=1.0, description="置信度")
    category: Optional[str] = Field(None, description="分类")
    metadata: Optional[dict] = Field(None, description="扩展字段")


class PluginRuleUpdate(BaseModel):
    """更新规则请求"""
    pattern: Optional[str] = None
    replacement: Optional[str] = None
    description: Optional[str] = None
    severity: Optional[str] = None
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    category: Optional[str] = None
    metadata: Optional[dict] = None
    enabled: Optional[bool] = None


class PluginRuleResponse(BaseModel):
    """规则响应"""
    id: UUID
    plugin_name: str
    rule_type: str
    pattern: str
    replacement: Optional[str] = None
    description: Optional[str] = None
    severity: str
    confidence: float
    category: Optional[str] = None
    metadata: Optional[dict] = None
    enabled: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class PluginRuleListResponse(BaseModel):
    """规则列表响应"""
    total: int
    rules: list[PluginRuleResponse]


class SensitiveWordCreate(BaseModel):
    """创建敏感词请求"""
    word: str = Field(..., min_length=1, max_length=500, description="敏感词")
    category: str = Field(..., description="类别")
    severity: str = Field("error", description="严重程度")
    source: Optional[str] = Field(None, description="来源")


class SensitiveWordResponse(BaseModel):
    """敏感词响应"""
    id: UUID
    word: str
    category: str
    severity: str
    source: Optional[str] = None
    enabled: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class SensitiveWordListResponse(BaseModel):
    """敏感词列表响应"""
    total: int
    words: list[SensitiveWordResponse]


class PluginPromptCreate(BaseModel):
    """创建/更新提示词请求"""
    plugin_name: str = Field(..., description="插件名称")
    system_prompt: str = Field(..., description="系统提示词")
    description: Optional[str] = Field(None, description="提示词描述")
    version: Optional[str] = Field(None, description="版本号")


class PluginPromptResponse(BaseModel):
    """提示词响应"""
    id: UUID
    plugin_name: str
    system_prompt: str
    description: Optional[str] = None
    version: Optional[str] = None
    enabled: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


# ==================== 统计 ====================

class TaskStatistics(BaseModel):
    """校对任务统计"""
    total_tasks: int = 0
    completed_tasks: int = 0
    total_issues: int = 0
    issues_by_category: dict[str, int] = {}
    issues_by_severity: dict[str, int] = {}
    accepted_count: int = 0
    ignored_count: int = 0
    false_positive_count: int = 0


# ==================== 通用 ====================

class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str = "ok"
    version: str
    database: str = "ok"
    redis: str = "ok"
    celery: str = "ok"


class ErrorResponse(BaseModel):
    """错误响应"""
    code: int
    message: str
    detail: Optional[str] = None

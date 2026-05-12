"""
规范化转换函数
用于将外部数据（API、AI 响应等）转换为 Domain 层枚举
"""
from app.models.models import IssueSeverity, TaskStatus, IssueAction


def normalize_severity(value: str | None) -> IssueSeverity:
    """将字符串转换为 IssueSeverity 枚举（兼容大小写）"""
    if not value:
        return IssueSeverity.WARNING
    try:
        return IssueSeverity(value.lower())
    except ValueError:
        return IssueSeverity.WARNING


def normalize_status(value: str | None) -> TaskStatus:
    """将字符串转换为 TaskStatus 枚举（兼容大小写）"""
    if not value:
        return TaskStatus.PENDING
    try:
        return TaskStatus(value.lower())
    except ValueError:
        return TaskStatus.PENDING


def normalize_action(value: str | None) -> IssueAction:
    """将字符串转换为 IssueAction 枚举（兼容大小写）"""
    if not value:
        return IssueAction.PENDING
    try:
        return IssueAction(value.lower())
    except ValueError:
        return IssueAction.PENDING

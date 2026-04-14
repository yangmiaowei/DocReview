"""
测试 issue 去重逻辑
"""
import pytest
from app.services.pipeline import ProofreadIssueDTO
from app.models.models import IssueCategory, IssueSeverity
from app.tasks.proofread_tasks import _deduplicate_issues


def create_issue(
    start: int,
    end: int,
    original_text: str,
    suggested_text: str = "",
    confidence: float = 0.9,
    severity: IssueSeverity = IssueSeverity.WARNING,
    category: IssueCategory = IssueCategory.TYPO,
) -> ProofreadIssueDTO:
    """创建测试用的 issue"""
    return ProofreadIssueDTO(
        category=category,
        severity=severity,
        original_text=original_text,
        suggested_text=suggested_text,
        position_start=start,
        position_end=end,
        description=f"测试 issue: {original_text}",
        confidence=confidence,
    )


def test_no_issues():
    """测试空列表"""
    result = _deduplicate_issues([])
    assert result == []


def test_no_overlapping_issues():
    """测试无重叠的情况"""
    issues = [
        create_issue(0, 5, "测试1"),
        create_issue(10, 15, "测试2"),
        create_issue(20, 25, "测试3"),
    ]
    result = _deduplicate_issues(issues)
    assert len(result) == 3


def test_identical_positions():
    """测试完全相同位置 - 保留置信度更高的"""
    issues = [
        create_issue(10, 15, "测试", confidence=0.8),
        create_issue(10, 15, "测试", confidence=0.9),
    ]
    result = _deduplicate_issues(issues)
    assert len(result) == 1
    assert result[0].confidence == 0.9


def test_overlapping_issues_keep_longer():
    """测试重叠情况 - 保留范围更大的"""
    issues = [
        create_issue(10, 15, "测试1"),
        create_issue(10, 20, "测试更长", confidence=0.8),
    ]
    result = _deduplicate_issues(issues)
    assert len(result) == 1
    assert result[0].original_text == "测试更长"


def test_overlapping_issues_same_length():
    """测试重叠情况 - 相同长度保留置信度更高的"""
    issues = [
        create_issue(10, 15, "测试1", confidence=0.8),
        create_issue(10, 15, "测试2", confidence=0.9),
    ]
    result = _deduplicate_issues(issues)
    assert len(result) == 1
    assert result[0].confidence == 0.9


def test_overlapping_issues_error_priority():
    """测试重叠情况 - error 优先级更高"""
    issues = [
        create_issue(10, 15, "测试1", severity=IssueSeverity.WARNING),
        create_issue(10, 15, "测试2", severity=IssueSeverity.ERROR, confidence=0.7),
    ]
    result = _deduplicate_issues(issues)
    assert len(result) == 1
    assert result[0].severity == IssueSeverity.ERROR


def test_multiple_overlaps():
    """测试多个重叠的情况"""
    issues = [
        create_issue(0, 10, "测试1"),
        create_issue(5, 15, "测试2"),  # 与前一个重叠
        create_issue(15, 20, "测试3"),  # 无重叠
        create_issue(18, 25, "测试4"),  # 与前一个重叠
    ]
    result = _deduplicate_issues(issues)
    assert len(result) == 2
    # 应该保留测试1（更长）和测试3


def test_no_position_issues():
    """测试无位置信息的 issues"""
    issues = [
        create_issue(10, 15, "测试1"),
        ProofreadIssueDTO(
            category=IssueCategory.TYPO,
            severity=IssueSeverity.WARNING,
            original_text="无位置",
            description="无位置信息的 issue",
            position_start=None,
            position_end=None,
        ),
    ]
    result = _deduplicate_issues(issues)
    assert len(result) == 2


def test_only_no_position_issues():
    """测试只有无位置信息的 issues"""
    issues = [
        ProofreadIssueDTO(
            category=IssueCategory.TYPO,
            severity=IssueSeverity.WARNING,
            original_text="无位置1",
            description="无位置信息的 issue",
            position_start=None,
            position_end=None,
        ),
        ProofreadIssueDTO(
            category=IssueCategory.TYPO,
            severity=IssueSeverity.WARNING,
            original_text="无位置2",
            description="无位置信息的 issue",
            position_start=None,
            position_end=None,
        ),
    ]
    result = _deduplicate_issues(issues)
    assert len(result) == 2


def test_partial_overlap():
    """测试部分重叠的情况"""
    issues = [
        create_issue(10, 20, "测试A"),
        create_issue(15, 25, "测试B"),
    ]
    result = _deduplicate_issues(issues)
    assert len(result) == 1
    # 第一个更长，应该保留第一个
    assert result[0].original_text == "测试A"


def test_nested_issues():
    """测试嵌套的情况（一个完全包含另一个）"""
    issues = [
        create_issue(10, 20, "外层"),
        create_issue(12, 18, "内层"),
    ]
    result = _deduplicate_issues(issues)
    assert len(result) == 1
    # 外层更长，应该保留外层
    assert result[0].original_text == "外层"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

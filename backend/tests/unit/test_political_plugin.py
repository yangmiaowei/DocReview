"""
政治差错检测插件单元测试（规则引擎部分）
"""
import pytest
import asyncio

from app.services.plugins.political_plugin import PoliticalPlugin
from app.services.pipeline import ProofreadContext
from app.models.models import IssueCategory, IssueSeverity


@pytest.fixture
def plugin():
    return PoliticalPlugin()


@pytest.fixture
def make_context():
    def _make(text: str) -> ProofreadContext:
        return ProofreadContext(text=text)
    return _make


class TestPoliticalPluginRules:
    """政治差错检测插件规则测试"""

    def test_detect_taiwan_president(self, plugin, make_context):
        """测试涉台表述检测"""
        issues = plugin._rule_based_check("新闻报道了台湾总统的最新讲话。")

        assert len(issues) >= 1
        tw_issue = next(
            (i for i in issues if "台湾总统" in i.original_text), None
        )
        assert tw_issue is not None
        assert tw_issue.suggested_text == "台湾地区领导人"
        assert tw_issue.severity == IssueSeverity.ERROR

    def test_detect_taiwan_government(self, plugin, make_context):
        """测试涉台政府表述检测"""
        issues = plugin._rule_based_check("台湾政府发表了声明。")

        assert len(issues) >= 1
        assert any(i.suggested_text == "台湾当局" for i in issues)

    def test_detect_institution_error(self, plugin, make_context):
        """测试机构名称检测"""
        issues = plugin._rule_based_check("该案件由最高法院审理。")

        assert len(issues) >= 1
        inst_issue = next(
            (i for i in issues if "最高法院" in i.original_text), None
        )
        assert inst_issue is not None
        assert inst_issue.suggested_text == "最高人民法院"

    def test_detect_two_chinas(self, plugin, make_context):
        """测试"两个中国"检测"""
        issues = plugin._rule_based_check("文章中提到了两个中国的概念。")

        assert len(issues) >= 1
        assert any("两个中国" in i.original_text for i in issues)

    def test_clean_political_text(self, plugin, make_context):
        """测试正确政治表述不误报"""
        issues = plugin._rule_based_check(
            "台湾地区领导人出席了活动。最高人民法院公布了判决结果。"
        )

        # 正确表述不应有规则引擎的报告
        assert len(issues) == 0

"""
固定搭配纠正插件
审核和纠正标准政治术语、专业术语、法律术语的固定搭配
规则从数据库加载
"""
import re
from typing import Optional

from app.core.logging import get_logger
from app.models.models import IssueCategory, IssueSeverity
from app.services.pipeline import BasePlugin, ProofreadContext, ProofreadIssueDTO
from app.services.llm_client import llm_client, chunk_text
from app.services.rule_service import rule_service

logger = get_logger(__name__)

DEFAULT_COLLOCATION_DICT: dict[str, tuple[str, str]] = {
    "一带一路倡议": ("'一带一路'倡议", "'一带一路'应加引号"),
    "人类命运共同体理念": ("人类命运共同体理念", "正确搭配"),
    "深化改革开放": ("深化改革开放", "正确搭配"),
    "落实执行": ("贯彻落实", "'落实'与'执行'语义重复，应使用'贯彻落实'"),
    "任务艰苦": ("任务艰巨", "'艰苦'通常修饰环境/条件，'艰巨'修饰任务"),
    "完善和健全": ("健全和完善", "固定搭配应为'健全和完善'"),
    "制定规划": ("制定规划", "正确搭配"),
    "制订规划": ("制定规划", "'制订'用于具体文件，'制定'用于抽象方案"),
    "制定方案": ("制订方案", "'制定'用于抽象方案，'制订'用于具体文件"),
    "树立观念": ("树立观念", "正确搭配"),
    "建立观念": ("树立观念", "'观念'应与'树立'搭配，而非'建立'"),
    "执行任务": ("执行任务", "正确搭配"),
    "履行任务": ("执行任务", "'任务'应与'执行'搭配，'履行'搭配'职责/义务'"),
    "履行职责": ("履行职责", "正确搭配"),
    "执行职责": ("履行职责", "'职责'应与'履行'搭配"),
    "发挥作用": ("发挥作用", "正确搭配"),
    "发挥功能": ("发挥作用", "'功能'应与'实现'搭配，'发挥'搭配'作用'"),
    "坚守底线": ("坚守底线", "正确搭配"),
    "守住底线": ("坚守底线", "标准表述为'坚守底线'"),
    "开展活动": ("开展活动", "正确搭配"),
    "举办活动": ("举办活动", "正确搭配"),
    "展开活动": ("开展活动", "标准用法为'开展活动'"),
}

DEFAULT_COLLOCATION_ERRORS = {
    k: v for k, v in DEFAULT_COLLOCATION_DICT.items() if k != v[0]
}

DEFAULT_SYSTEM_PROMPT = """你是一位专业的中文公文校对专家，专注于固定搭配审核。

你需要检查文本中以下类型的搭配问题：
1. 政治术语搭配：党政公文中的标准搭配用法
2. 专业术语搭配：各领域的专业术语标准用法
3. 法律术语搭配：法律文件中的标准用法
4. 动宾搭配：动词与宾语的搭配是否得当
5. 固定短语：约定俗成的固定短语是否使用正确

请以 JSON 格式返回检测结果：
{
    "issues": [
        {
            "original_text": "错误的搭配文本",
            "suggested_text": "正确的搭配文本",
            "description": "搭配错误说明",
            "severity": "error/warning",
            "confidence": 0.0-1.0
        }
    ]
}

如果没有发现问题，返回 {"issues": []}

注意：只报告搭配问题，不要报告其他类型的语法或知识错误。"""


class CollocationPlugin(BasePlugin):
    """固定搭配纠正插件"""

    name = "collocation"
    display_name = "固定搭配纠正"
    description = "审核和纠正标准政治术语、专业术语、法律术语的固定搭配"
    category = "ai"
    version = "2.0.0"

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        self.collocation_errors: dict[str, tuple[str, str]] = {}
        self.system_prompt: str = ""

    async def initialize(self) -> None:
        """从数据库加载规则"""
        self._load_collocation_errors()
        self._load_system_prompt()
        logger.info(f"固定搭配插件初始化完成: {len(self.collocation_errors)}条规则")

    def _load_collocation_errors(self) -> None:
        """加载搭配错误规则"""
        rules = rule_service.get_rules_by_plugin("collocation", "collocation_error")
        if rules:
            self.collocation_errors = {}
            for r in rules:
                if r.replacement:
                    self.collocation_errors[r.pattern] = (r.replacement, r.description or "")
        else:
            self.collocation_errors = DEFAULT_COLLOCATION_ERRORS.copy()

    def _load_system_prompt(self) -> None:
        """加载系统提示词"""
        prompt = rule_service.get_prompt_by_plugin("collocation")
        if prompt:
            self.system_prompt = prompt
        else:
            self.system_prompt = DEFAULT_SYSTEM_PROMPT

    async def proofread(self, context: ProofreadContext) -> list[ProofreadIssueDTO]:
        issues: list[ProofreadIssueDTO] = []
        text = context.text

        issues.extend(self._rule_based_check(text))

        try:
            ai_issues = await self._ai_check(text)
            existing_texts = {i.original_text for i in issues}
            for issue in ai_issues:
                if issue.original_text not in existing_texts:
                    issues.append(issue)
        except Exception as e:
            logger.warning(f"大模型搭配检查失败，仅使用规则结果: {e}")

        logger.info(f"固定搭配检查完成，发现 {len(issues)} 个问题")
        return issues

    def _rule_based_check(self, text: str) -> list[ProofreadIssueDTO]:
        """规则引擎搭配检查"""
        issues = []
        for wrong, (correct, desc) in self.collocation_errors.items():
            start = 0
            while True:
                pos = text.find(wrong, start)
                if pos == -1:
                    break
                line_num = text[:pos].count("\n") + 1
                issues.append(
                    ProofreadIssueDTO(
                        category=IssueCategory.COLLOCATION,
                        severity=IssueSeverity.WARNING,
                        original_text=wrong,
                        suggested_text=correct,
                        description=desc,
                        position_start=pos,
                        position_end=pos + len(wrong),
                        line_number=line_num,
                        context=text[max(0, pos - 15) : min(len(text), pos + len(wrong) + 15)],
                        rule_id="collocation_dict",
                        confidence=0.9,
                    )
                )
                start = pos + len(wrong)
        return issues

    async def _ai_check(self, text: str) -> list[ProofreadIssueDTO]:
        """大模型搭配检查"""
        issues = []
        chunks = chunk_text(text)

        for offset, chunk in chunks:
            try:
                result = await llm_client.chat_json(
                    system_prompt=self.system_prompt,
                    user_message=f"请检查以下文本中的搭配问题：\n\n{chunk}",
                )

                for item in result.get("issues", []):
                    original = item.get("original_text", "")
                    pos = text.find(original, offset)
                    line_num = text[:pos].count("\n") + 1 if pos >= 0 else None

                    issues.append(
                        ProofreadIssueDTO(
                            category=IssueCategory.COLLOCATION,
                            severity=IssueSeverity.WARNING
                            if item.get("severity") != "error"
                            else IssueSeverity.ERROR,
                            original_text=original,
                            suggested_text=item.get("suggested_text"),
                            description=item.get("description", "搭配不当"),
                            position_start=pos if pos >= 0 else None,
                            position_end=pos + len(original) if pos >= 0 else None,
                            line_number=line_num,
                            context=text[
                                max(0, pos - 15) : min(len(text), pos + len(original) + 15)
                            ]
                            if pos >= 0
                            else None,
                            rule_id="collocation_ai",
                            confidence=float(item.get("confidence", 0.7)),
                        )
                    )
            except Exception as e:
                logger.error(f"AI 搭配检查分段处理失败: {e}")
                continue

        return issues

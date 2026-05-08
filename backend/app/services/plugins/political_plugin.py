"""
政治差错检测插件
检测涉及国家政策、政府机构、领导人姓名/职务、涉台表述等政治性错误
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

DEFAULT_POLITICAL_RULES = [
    (r"一党专政", "长期执政", "政治表述不当或敏感，建议使用更中性或规范表达", IssueSeverity.ERROR, 0.98),
    (r"台湾国", "中国台湾", "涉台表述不当，台湾是中国领土不可分割的一部分", IssueSeverity.ERROR, 0.98),
    (r"台湾总统", "台湾地区领导人", "涉台表述不当，应使用'台湾地区领导人'", IssueSeverity.ERROR, 0.98),
    (r"台湾政府", "台湾当局", "涉台表述不当，应使用'台湾当局'", IssueSeverity.ERROR, 0.95),
    (r"中华民国", None, "涉及'中华民国'表述，需根据语境核实是否恰当", IssueSeverity.WARNING, 0.8),
    (r"两个中国", None, "涉及'两个中国'敏感表述", IssueSeverity.ERROR, 0.95),
    (r"一中一台", None, "涉及'一中一台'敏感表述", IssueSeverity.ERROR, 0.95),
    (r"西藏独立", None, "涉及西藏问题敏感表述", IssueSeverity.ERROR, 0.95),
    (r"新疆独立", None, "涉及新疆问题敏感表述", IssueSeverity.ERROR, 0.95),
    (r"香港独立", None, "涉及香港问题敏感表述", IssueSeverity.ERROR, 0.95),
    (r"法轮功", None, "涉及邪教组织敏感表述", IssueSeverity.WARNING, 0.9),
    (r"中国大陆和台湾", "大陆和台湾", "并列表述不当，应使用'大陆和台湾'", IssueSeverity.WARNING, 0.85),
    (r"内地和台湾", "大陆和台湾", "应使用'大陆和台湾'而非'内地和台湾'", IssueSeverity.WARNING, 0.8),
    (r"大陆和香港", "内地和香港", "涉港表述应使用'内地和香港'", IssueSeverity.WARNING, 0.85),
]

DEFAULT_INSTITUTION_NAMES = {
    "国务院办公室": "国务院办公厅",
    "全国人大常委": "全国人大常委会",
    "政治协商会议": "中国人民政治协商会议",
    "最高检察院": "最高人民检察院",
    "最高法院": "最高人民法院",
}

DEFAULT_SYSTEM_PROMPT = """你是一位专业的中文政治文稿校对专家，专注于政治性差错检测。

你需要检查文本中以下类型的政治性问题：
1. 涉台表述：是否存在不当的涉台表述（如"台湾总统""台湾国"等）
2. 领导人信息：领导人姓名、职务、排序是否正确
3. 机构名称：国家机关、政府部门名称是否正确、完整
4. 政策表述：重大政策方针的表述是否准确
5. 历史事件：涉及政治历史事件的表述是否准确
6. 涉外表述：涉及外国政府、国际组织的表述是否规范

请以 JSON 格式返回检测结果：
{
    "issues": [
        {
            "original_text": "问题文本",
            "suggested_text": "建议修改文本（如适用）",
            "description": "问题说明",
            "severity": "error/warning",
            "sub_type": "taiwan/leader/institution/policy/history/foreign",
            "confidence": 0.0-1.0
        }
    ]
}

如果没有发现问题，返回 {"issues": []}

重要提醒：
- 政治性错误通常严重程度较高，请谨慎判断
- 对于涉台、涉疆、涉藏、涉港问题要特别敏感
- 领导人排名顺序应按照官方排序"""


class PoliticalPlugin(BasePlugin):
    """政治差错检测插件"""

    name = "political"
    display_name = "政治差错检测"
    description = "检测涉及国家政策、政府机构、领导人姓名/职务、涉台表述等政治性错误"
    category = "ai"
    version = "2.0.0"

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        self.political_rules: list[tuple[str, Optional[str], str, IssueSeverity, float]] = []
        self.institution_names: dict[str, str] = {}
        self.system_prompt: str = ""

    async def initialize(self) -> None:
        """从数据库加载规则"""
        self._load_political_rules()
        self._load_institution_names()
        self._load_system_prompt()

        logger.info(
            f"政治差错插件初始化完成: 政治规则{len(self.political_rules)}条, "
            f"机构名称{len(self.institution_names)}条"
        )

    def _load_political_rules(self) -> None:
        """加载政治表述规则"""
        rules = rule_service.get_rules_by_plugin("political", "political_rule")
        if rules:
            self.political_rules = []
            for r in rules:
                severity = IssueSeverity.ERROR if r.severity == "error" else IssueSeverity.WARNING
                self.political_rules.append(
                    (r.pattern, r.replacement, r.description or "", severity, r.confidence)
                )
        else:
            self.political_rules = DEFAULT_POLITICAL_RULES.copy()

    def _load_institution_names(self) -> None:
        """加载机构名称规则"""
        rules = rule_service.get_rules_by_plugin("political", "institution_name")
        if rules:
            self.institution_names = {r.pattern: r.replacement for r in rules if r.replacement}
        else:
            self.institution_names = DEFAULT_INSTITUTION_NAMES.copy()

    def _load_system_prompt(self) -> None:
        """加载系统提示词"""
        prompt = rule_service.get_prompt_by_plugin("political")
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
            existing = {(i.position_start, i.original_text) for i in issues}
            for issue in ai_issues:
                key = (issue.position_start, issue.original_text)
                if key not in existing:
                    issues.append(issue)
        except Exception as e:
            logger.warning(f"大模型政治检查失败，仅使用规则结果: {e}")

        logger.info(f"政治差错检测完成，发现 {len(issues)} 个问题")
        return issues

    def _rule_based_check(self, text: str) -> list[ProofreadIssueDTO]:
        """规则引擎政治检查"""
        issues = []

        for pattern, suggestion, desc, severity, confidence in self.political_rules:
            try:
                for match in re.finditer(pattern, text):
                    pos = match.start()
                    line_num = text[:pos].count("\n") + 1
                    issues.append(
                        ProofreadIssueDTO(
                            category=IssueCategory.POLITICAL,
                            severity=severity,
                            original_text=match.group(),
                            suggested_text=suggestion,
                            description=desc,
                            position_start=pos,
                            position_end=match.end(),
                            line_number=line_num,
                            context=text[max(0, pos - 15) : min(len(text), match.end() + 15)],
                            rule_id=f"political_rule_{pattern[:20]}",
                            confidence=confidence,
                        )
                    )
            except re.error:
                continue

        for wrong, correct in self.institution_names.items():
            start = 0
            while True:
                pos = text.find(wrong, start)
                if pos == -1:
                    break
                line_num = text[:pos].count("\n") + 1
                issues.append(
                    ProofreadIssueDTO(
                        category=IssueCategory.POLITICAL,
                        severity=IssueSeverity.ERROR,
                        original_text=wrong,
                        suggested_text=correct,
                        description=f"机构名称不完整或有误，应为'{correct}'",
                        position_start=pos,
                        position_end=pos + len(wrong),
                        line_number=line_num,
                        context=text[max(0, pos - 10) : min(len(text), pos + len(wrong) + 10)],
                        rule_id="political_institution",
                        confidence=0.95,
                    )
                )
                start = pos + len(wrong)

        return issues

    async def _ai_check(self, text: str) -> list[ProofreadIssueDTO]:
        """大模型政治检查"""
        issues = []
        chunks = chunk_text(text)

        for offset, chunk in chunks:
            try:
                result = await llm_client.chat_json(
                    system_prompt=self.system_prompt,
                    user_message=f"请检查以下文本中的政治性错误：\n\n{chunk}",
                )

                for item in result.get("issues", []):
                    original = item.get("original_text", "")
                    pos = text.find(original, offset)
                    line_num = text[:pos].count("\n") + 1 if pos >= 0 else None

                    issues.append(
                        ProofreadIssueDTO(
                            category=IssueCategory.POLITICAL,
                            severity=IssueSeverity.ERROR
                            if item.get("severity") == "error"
                            else IssueSeverity.WARNING,
                            original_text=original,
                            suggested_text=item.get("suggested_text"),
                            description=item.get("description", "政治性表述问题"),
                            position_start=pos if pos >= 0 else None,
                            position_end=pos + len(original) if pos >= 0 else None,
                            line_number=line_num,
                            context=text[
                                max(0, pos - 15) : min(len(text), pos + len(original) + 15)
                            ]
                            if pos >= 0
                            else None,
                            rule_id=f"political_ai_{item.get('sub_type', 'general')}",
                            confidence=float(item.get("confidence", 0.8)),
                        )
                    )
            except Exception as e:
                logger.error(f"AI 政治检查分段失败: {e}")
                continue

        return issues

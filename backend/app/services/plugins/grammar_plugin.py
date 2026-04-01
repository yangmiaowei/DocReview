"""
语序检查 & 语法检查插件
检测语序颠倒、成分残缺、搭配不当等语法问题
"""
import re
from typing import Optional

from app.core.logging import get_logger
from app.models.models import IssueCategory, IssueSeverity
from app.services.pipeline import BasePlugin, ProofreadContext, ProofreadIssueDTO

logger = get_logger(__name__)

# 常见语序错误模式
WORD_ORDER_RULES = [
    # (错误模式, 建议修改, 描述, 置信度)
    (r"避免不再", "避免再次", "双重否定使用不当，'避免不再'表意相反", 0.9),
    (r"防止不要", "防止", "'防止'与'不要'语义重复", 0.9),
    (r"切忌不要", "切忌", "'切忌'本身含有'不要'之意，不应重复", 0.95),
    (r"严禁不得", "严禁", "'严禁'与'不得'语义重复", 0.9),
    (r"难道不是.*吗[^？?]", None, "反问句缺少问号", 0.7),
    (r"不但.*而且.*不但", None, "'不但……而且……'关联词重复使用", 0.8),
    (r"之所以.*是因为.*的原因", None, "'是因为'与'的原因'语义重复", 0.85),
    (r"大约.*左右", None, "'大约'与'左右'语义重复，选用其一即可", 0.8),
    (r"非常.*极了", None, "'非常'与'极了'程度副词重复", 0.8),
    (r"最.*之一", None, "'最……之一'搭配不当，最高级不应与'之一'连用", 0.6),
    (r"被.*所.*被", None, "被字句重复使用", 0.85),
    (r"对于对", None, "介词'对于'重复使用", 0.9),
]

# 成分残缺模式
INCOMPLETE_PATTERNS = [
    (r"通过.*使.*使", None, "多余的'使'字，造成句子成分累赘", 0.7),
    (r"经过.*使得", None, "'经过……使得……'句式中可能缺少主语", 0.6),
]

# 常见搭配不当
COLLOCATION_ERRORS = [
    (r"提高水平", None, None, 0.0),  # 正确搭配，排除
    (r"提高质量", None, None, 0.0),
    (r"改善生活", None, None, 0.0),
    (r"提高认识", None, None, 0.0),
    (r"增加速度", "提高速度", "'速度'应与'提高'搭配，而非'增加'", 0.85),
    (r"增强水平", "提高水平", "'水平'应与'提高'搭配，而非'增强'", 0.85),
    (r"增进效率", "提高效率", "'效率'应与'提高'搭配，而非'增进'", 0.85),
    (r"发扬优点", "发扬优势", "'发扬'通常与'优势''传统''精神'搭配", 0.7),
    (r"刻苦锻炼", "刻苦训练", "'刻苦'通常与'训练''学习'搭配，而非'锻炼'", 0.6),
]


class GrammarPlugin(BasePlugin):
    """语法与语序检查插件"""

    name = "grammar"
    display_name = "语法检查"
    description = "检测语序颠倒、成分残缺、搭配不当、语义重复等语法问题"
    category = "traditional"
    version = "1.0.0"

    async def proofread(self, context: ProofreadContext) -> list[ProofreadIssueDTO]:
        issues: list[ProofreadIssueDTO] = []
        text = context.text

        # 1. 语序错误检查
        for pattern, suggestion, desc, confidence in WORD_ORDER_RULES:
            try:
                for match in re.finditer(pattern, text):
                    pos = match.start()
                    line_num = text[:pos].count("\n") + 1
                    issues.append(
                        ProofreadIssueDTO(
                            category=IssueCategory.WORD_ORDER,
                            severity=IssueSeverity.WARNING,
                            original_text=match.group(),
                            suggested_text=suggestion,
                            description=desc,
                            position_start=pos,
                            position_end=match.end(),
                            line_number=line_num,
                            context=text[max(0, pos - 15):min(len(text), match.end() + 15)],
                            rule_id=f"grammar_order_{pattern[:20]}",
                            confidence=confidence,
                        )
                    )
            except re.error:
                continue

        # 2. 成分残缺检查
        for pattern, suggestion, desc, confidence in INCOMPLETE_PATTERNS:
            try:
                for match in re.finditer(pattern, text):
                    pos = match.start()
                    line_num = text[:pos].count("\n") + 1
                    issues.append(
                        ProofreadIssueDTO(
                            category=IssueCategory.GRAMMAR,
                            severity=IssueSeverity.WARNING,
                            original_text=match.group(),
                            suggested_text=suggestion,
                            description=desc,
                            position_start=pos,
                            position_end=match.end(),
                            line_number=line_num,
                            context=text[max(0, pos - 15):min(len(text), match.end() + 15)],
                            rule_id="grammar_incomplete",
                            confidence=confidence,
                        )
                    )
            except re.error:
                continue

        # 3. 搭配不当检查
        for pattern, suggestion, desc, confidence in COLLOCATION_ERRORS:
            if confidence == 0.0:
                continue  # 跳过正确搭配
            try:
                for match in re.finditer(pattern, text):
                    pos = match.start()
                    line_num = text[:pos].count("\n") + 1
                    issues.append(
                        ProofreadIssueDTO(
                            category=IssueCategory.GRAMMAR,
                            severity=IssueSeverity.WARNING,
                            original_text=match.group(),
                            suggested_text=suggestion,
                            description=desc,
                            position_start=pos,
                            position_end=match.end(),
                            line_number=line_num,
                            context=text[max(0, pos - 15):min(len(text), match.end() + 15)],
                            rule_id="grammar_collocation",
                            confidence=confidence,
                        )
                    )
            except re.error:
                continue

        logger.info(f"语法检查完成，发现 {len(issues)} 个问题")
        return issues

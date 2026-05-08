"""
标点符号规范插件
检测重复标点、中英文标点混用、缺失标点等
规则从数据库加载
"""
import re
from typing import Optional

from app.core.logging import get_logger
from app.models.models import IssueCategory, IssueSeverity
from app.services.pipeline import BasePlugin, ProofreadContext, ProofreadIssueDTO
from app.services.rule_service import rule_service

logger = get_logger(__name__)

DEFAULT_EN_TO_CN_PUNCTUATION = {
    ",": "，",
    ".": "。",
    "?": "？",
    "!": "！",
    ":": "：",
    ";": "；",
    "(": "（",
    ")": "）",
    "[": "【",
    "]": "】",
    '"': "「",
}


class PunctuationPlugin(BasePlugin):
    """标点符号规范插件"""

    name = "punctuation"
    display_name = "标点规范"
    description = "检测重复标点、中英文标点混用、缺失标点等标点符号问题"
    category = "traditional"
    version = "2.0.0"

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        self.en_to_cn_punctuation: dict[str, str] = {}

    async def initialize(self) -> None:
        """从数据库加载规则"""
        self._load_punctuation_mapping()
        logger.info(f"标点规范插件初始化完成: {len(self.en_to_cn_punctuation)}条映射")

    def _load_punctuation_mapping(self) -> None:
        """加载中英文标点映射"""
        rules = rule_service.get_rules_by_plugin("punctuation", "en_cn_mapping")
        if rules:
            self.en_to_cn_punctuation = {r.pattern: r.replacement for r in rules if r.replacement}
        else:
            self.en_to_cn_punctuation = DEFAULT_EN_TO_CN_PUNCTUATION.copy()

    async def proofread(self, context: ProofreadContext) -> list[ProofreadIssueDTO]:
        issues: list[ProofreadIssueDTO] = []
        text = context.text

        issues.extend(self._check_repeated_punctuation(text))
        issues.extend(self._check_mixed_punctuation(text))
        issues.extend(self._check_missing_punctuation(text))
        issues.extend(self._check_punctuation_rules(text))

        logger.info(f"标点规范检查完成，发现 {len(issues)} 个问题")
        return issues

    def _check_repeated_punctuation(self, text: str) -> list[ProofreadIssueDTO]:
        """检测重复标点"""
        issues = []
        pattern = re.compile(r"([，。？！：；、""''【】（）\.\,\?\!\:\;])\1+")
        for match in pattern.finditer(text):
            punct = match.group(1)
            if punct in "…—":
                continue
            pos = match.start()
            line_num = text[:pos].count("\n") + 1
            issues.append(
                ProofreadIssueDTO(
                    category=IssueCategory.PUNCTUATION,
                    severity=IssueSeverity.WARNING,
                    original_text=match.group(),
                    suggested_text=punct,
                    description=f"标点符号'{punct}'重复出现，建议只保留一个",
                    position_start=pos,
                    position_end=match.end(),
                    line_number=line_num,
                    context=text[max(0, pos - 10) : min(len(text), match.end() + 10)],
                    rule_id="punct_repeated",
                    confidence=0.95,
                )
            )
        return issues

    def _check_mixed_punctuation(self, text: str) -> list[ProofreadIssueDTO]:
        """检测中英文标点混用"""
        issues = []
        en_context_pattern = re.compile(r"[a-zA-Z0-9_./@#$%&*+=\-]")

        for i, char in enumerate(text):
            if char in self.en_to_cn_punctuation:
                prev_char = text[i - 1] if i > 0 else ""
                next_char = text[i + 1] if i < len(text) - 1 else ""

                if en_context_pattern.match(prev_char) and en_context_pattern.match(next_char):
                    continue

                prev_is_cjk = bool(re.match(r"[\u4e00-\u9fa5]", prev_char)) if prev_char else False
                next_is_cjk = bool(re.match(r"[\u4e00-\u9fa5]", next_char)) if next_char else False

                if prev_is_cjk or next_is_cjk:
                    cn_punct = self.en_to_cn_punctuation[char]
                    line_num = text[:i].count("\n") + 1
                    issues.append(
                        ProofreadIssueDTO(
                            category=IssueCategory.PUNCTUATION,
                            severity=IssueSeverity.INFO,
                            original_text=char,
                            suggested_text=cn_punct,
                            description=f"中文语境中使用了英文标点'{char}'，建议替换为中文标点'{cn_punct}'",
                            position_start=i,
                            position_end=i + 1,
                            line_number=line_num,
                            context=text[max(0, i - 10) : min(len(text), i + 11)],
                            rule_id="punct_mixed_en_cn",
                            confidence=0.8,
                        )
                    )
        return issues

    def _check_missing_punctuation(self, text: str) -> list[ProofreadIssueDTO]:
        """检测缺失标点（长句无标点）"""
        issues = []
        lines = text.split("\n")
        char_offset = 0

        for line_idx, line in enumerate(lines):
            stripped = line.strip()
            if not stripped:
                char_offset += len(line) + 1
                continue

            if len(stripped) > 20:
                last_char = stripped[-1]
                if not re.match(
                    r"[。？！；：、，\.\?\!\;\:\,\n\r…—」』）】\]\)\"]", last_char
                ):
                    if not re.match(r"^[#\d一二三四五六七八九十]+[\.\、]", stripped):
                        pos = char_offset + len(line.rstrip()) - 1
                        issues.append(
                            ProofreadIssueDTO(
                                category=IssueCategory.PUNCTUATION,
                                severity=IssueSeverity.INFO,
                                original_text=stripped[-5:] if len(stripped) >= 5 else stripped,
                                suggested_text=None,
                                description="该行末尾缺少标点符号",
                                position_start=pos,
                                position_end=pos + 1,
                                line_number=line_idx + 1,
                                context=stripped[-20:] if len(stripped) >= 20 else stripped,
                                rule_id="punct_missing_end",
                                confidence=0.5,
                            )
                        )

            char_offset += len(line) + 1

        return issues

    def _check_punctuation_rules(self, text: str) -> list[ProofreadIssueDTO]:
        """检测标点使用规范"""
        issues = []

        wrong_ellipsis = re.compile(r"\.{3,6}|。{2,}|…(?!…)|(?<!…)…")
        for match in wrong_ellipsis.finditer(text):
            if match.group() == "……":
                continue
            pos = match.start()
            line_num = text[:pos].count("\n") + 1
            issues.append(
                ProofreadIssueDTO(
                    category=IssueCategory.PUNCTUATION,
                    severity=IssueSeverity.INFO,
                    original_text=match.group(),
                    suggested_text="……",
                    description="省略号应使用标准形式'……'（两个三连点）",
                    position_start=pos,
                    position_end=match.end(),
                    line_number=line_num,
                    context=text[max(0, pos - 10) : min(len(text), match.end() + 10)],
                    rule_id="punct_ellipsis",
                    confidence=0.85,
                )
            )

        book_title_pattern = re.compile(r"《[^》]*、[^》]*》")
        for match in book_title_pattern.finditer(text):
            pos = match.start()
            line_num = text[:pos].count("\n") + 1
            issues.append(
                ProofreadIssueDTO(
                    category=IssueCategory.PUNCTUATION,
                    severity=IssueSeverity.WARNING,
                    original_text=match.group(),
                    suggested_text=None,
                    description="书名号内不应使用顿号，多个书名应分别使用书名号",
                    position_start=pos,
                    position_end=match.end(),
                    line_number=line_num,
                    context=text[max(0, pos - 10) : min(len(text), match.end() + 10)],
                    rule_id="punct_book_title_comma",
                    confidence=0.9,
                )
            )

        return issues

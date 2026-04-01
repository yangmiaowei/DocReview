"""
标点符号规范插件
检测重复标点、中英文标点混用、缺失标点等
"""
import re
from typing import Optional

from app.core.logging import get_logger
from app.models.models import IssueCategory, IssueSeverity
from app.services.pipeline import BasePlugin, ProofreadContext, ProofreadIssueDTO

logger = get_logger(__name__)

# 中英文标点映射
EN_TO_CN_PUNCTUATION = {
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

# 合法的英文标点场景（英文单词、数字、URL 等）
EN_CONTEXT_PATTERN = re.compile(r"[a-zA-Z0-9_./@#$%&*+=\-]")


class PunctuationPlugin(BasePlugin):
    """标点符号规范插件"""

    name = "punctuation"
    display_name = "标点规范"
    description = "检测重复标点、中英文标点混用、缺失标点等标点符号问题"
    category = "traditional"
    version = "1.0.0"

    async def proofread(self, context: ProofreadContext) -> list[ProofreadIssueDTO]:
        issues: list[ProofreadIssueDTO] = []
        text = context.text

        # 1. 重复标点检测
        issues.extend(self._check_repeated_punctuation(text))

        # 2. 中英文标点混用检测
        issues.extend(self._check_mixed_punctuation(text))

        # 3. 缺失标点检测
        issues.extend(self._check_missing_punctuation(text))

        # 4. 标点使用规范
        issues.extend(self._check_punctuation_rules(text))

        logger.info(f"标点规范检查完成，发现 {len(issues)} 个问题")
        return issues

    def _check_repeated_punctuation(self, text: str) -> list[ProofreadIssueDTO]:
        """检测重复标点"""
        issues = []
        # 匹配连续重复的标点（允许省略号和破折号）
        pattern = re.compile(r"([，。？！：；、""''【】（）\.\,\?\!\:\;])\1+")
        for match in pattern.finditer(text):
            punct = match.group(1)
            # 省略号（……）和破折号（——）除外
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
                    context=text[max(0, pos - 10):min(len(text), match.end() + 10)],
                    rule_id="punct_repeated",
                    confidence=0.95,
                )
            )
        return issues

    def _check_mixed_punctuation(self, text: str) -> list[ProofreadIssueDTO]:
        """检测中英文标点混用"""
        issues = []
        for i, char in enumerate(text):
            if char in EN_TO_CN_PUNCTUATION:
                # 检查上下文是否为英文环境
                prev_char = text[i - 1] if i > 0 else ""
                next_char = text[i + 1] if i < len(text) - 1 else ""

                # 如果前后都是英文/数字字符，则不报错
                if EN_CONTEXT_PATTERN.match(prev_char) and EN_CONTEXT_PATTERN.match(next_char):
                    continue

                # 如果前面是中文字符，后面也是，则应该用中文标点
                prev_is_cjk = bool(re.match(r"[\u4e00-\u9fa5]", prev_char)) if prev_char else False
                next_is_cjk = bool(re.match(r"[\u4e00-\u9fa5]", next_char)) if next_char else False

                if prev_is_cjk or next_is_cjk:
                    cn_punct = EN_TO_CN_PUNCTUATION[char]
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
                            context=text[max(0, i - 10):min(len(text), i + 11)],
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

            # 检查非空行是否以标点结尾（排除标题行、短行）
            if len(stripped) > 20:
                last_char = stripped[-1]
                if not re.match(
                    r"[。？！；：、，\.\?\!\;\:\,\n\r…—」』）】\]\)\"]", last_char
                ):
                    # 排除可能是标题的行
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

        # 省略号不规范（不是标准的两个三连点）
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
                    context=text[max(0, pos - 10):min(len(text), match.end() + 10)],
                    rule_id="punct_ellipsis",
                    confidence=0.85,
                )
            )

        # 书名号内不应有顿号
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
                    context=text[max(0, pos - 10):min(len(text), match.end() + 10)],
                    rule_id="punct_book_title_comma",
                    confidence=0.9,
                )
            )

        return issues

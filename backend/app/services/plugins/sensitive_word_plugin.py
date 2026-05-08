"""
敏感词过滤插件
支持政治、暴力、色情、违禁、广告等类别的敏感词检测
基于 AC 自动机高效匹配，敏感词从数据库加载
"""
import re
from typing import Optional

from app.core.logging import get_logger
from app.models.models import IssueCategory, IssueSeverity
from app.services.pipeline import BasePlugin, ProofreadContext, ProofreadIssueDTO
from app.services.rule_service import rule_service

logger = get_logger(__name__)


class ACNode:
    """AC 自动机节点"""

    def __init__(self):
        self.children: dict[str, "ACNode"] = {}
        self.fail: Optional["ACNode"] = None
        self.output: list[tuple[str, str]] = []


class ACAutomaton:
    """AC 自动机 - 用于高效多模式匹配"""

    def __init__(self):
        self.root = ACNode()

    def add_word(self, word: str, category: str) -> None:
        """添加敏感词"""
        node = self.root
        for char in word:
            if char not in node.children:
                node.children[char] = ACNode()
            node = node.children[char]
        node.output.append((word, category))

    def build(self) -> None:
        """构建失败指针"""
        from collections import deque

        queue = deque()

        for child in self.root.children.values():
            child.fail = self.root
            queue.append(child)

        while queue:
            node = queue.popleft()
            for char, child in node.children.items():
                queue.append(child)
                fail = node.fail
                while fail and char not in fail.children:
                    fail = fail.fail
                child.fail = fail.children[char] if fail and char in fail.children else self.root
                if child.fail == child:
                    child.fail = self.root
                child.output = child.output + child.fail.output

    def search(self, text: str) -> list[tuple[int, str, str]]:
        """
        搜索文本中的敏感词
        Returns:
            list of (position, word, category)
        """
        results = []
        node = self.root
        for i, char in enumerate(text):
            while node and char not in node.children:
                node = node.fail
            if not node:
                node = self.root
                continue
            node = node.children[char]
            for word, category in node.output:
                start = i - len(word) + 1
                results.append((start, word, category))
        return results


DEFAULT_SENSITIVE_WORDS = {
    "political": [],
    "violence": [
        "暴力袭击",
        "恐怖袭击",
        "炸弹制作",
        "枪支制造",
    ],
    "pornography": [],
    "advertising": [
        "免费领取",
        "点击领取",
        "扫码领取",
        "限时优惠",
        "仅限今天",
        "加微信",
        "加QQ",
        "代开发票",
    ],
    "prohibited": [
        "代孕",
        "枪支买卖",
        "毒品交易",
    ],
}

DEFAULT_SEVERITY_MAP = {
    "political": "error",
    "violence": "error",
    "pornography": "error",
    "advertising": "warning",
    "prohibited": "error",
}

DEFAULT_CATEGORY_NAME_MAP = {
    "political": "政治敏感",
    "violence": "暴力内容",
    "pornography": "色情内容",
    "advertising": "广告内容",
    "prohibited": "违禁内容",
}


class SensitiveWordPlugin(BasePlugin):
    """敏感词过滤插件"""

    name = "sensitive_word"
    display_name = "敏感词过滤"
    description = "过滤政治、暴力、色情、违禁、广告等类别的敏感词"
    category = "traditional"
    version = "2.0.0"

    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        self._ac: Optional[ACAutomaton] = None
        self.severity_map: dict[str, str] = {}
        self.category_name_map: dict[str, str] = {}

    async def initialize(self) -> None:
        """从数据库加载敏感词"""
        self._ac = ACAutomaton()
        self._load_severity_map()
        self._load_category_name_map()
        self._load_sensitive_words()

        custom_words = self.config.get("custom_words", {})
        if isinstance(custom_words, dict):
            for category, words in custom_words.items():
                for word in words:
                    self._ac.add_word(word, category)

        self._ac.build()
        total = sum(len(words) for words in self._get_all_words().values())
        logger.info(f"敏感词库加载完成，共 {total} 个词条")

    def _load_severity_map(self) -> None:
        """加载严重程度映射"""
        rules = rule_service.get_rules_by_plugin("sensitive_word", "severity_map")
        if rules:
            self.severity_map = {}
            for r in rules:
                if r.metadata and "severity" in r.metadata:
                    self.severity_map[r.pattern] = r.metadata["severity"]
        else:
            self.severity_map = DEFAULT_SEVERITY_MAP.copy()

    def _load_category_name_map(self) -> None:
        """加载类别名称映射"""
        rules = rule_service.get_rules_by_plugin("sensitive_word", "category_name_map")
        if rules:
            self.category_name_map = {}
            for r in rules:
                if r.metadata and "name" in r.metadata:
                    self.category_name_map[r.pattern] = r.metadata["name"]
        else:
            self.category_name_map = DEFAULT_CATEGORY_NAME_MAP.copy()

    def _load_sensitive_words(self) -> None:
        """加载敏感词库"""
        db_words = rule_service.get_sensitive_words()
        if db_words:
            for category, words in db_words.items():
                for word in words:
                    self._ac.add_word(word, category)
        else:
            for category, words in DEFAULT_SENSITIVE_WORDS.items():
                for word in words:
                    self._ac.add_word(word, category)

    def _get_all_words(self) -> dict[str, list[str]]:
        """获取所有敏感词（用于统计）"""
        db_words = rule_service.get_sensitive_words()
        if db_words:
            return db_words
        return DEFAULT_SENSITIVE_WORDS

    async def proofread(self, context: ProofreadContext) -> list[ProofreadIssueDTO]:
        issues: list[ProofreadIssueDTO] = []
        text = context.text

        if not self._ac:
            await self.initialize()

        matches = self._ac.search(text)

        seen = set()
        for pos, word, category in matches:
            key = (pos, word)
            if key in seen:
                continue
            seen.add(key)

            line_num = text[:pos].count("\n") + 1
            ctx_start = max(0, pos - 15)
            ctx_end = min(len(text), pos + len(word) + 15)

            severity_str = self.severity_map.get(category, "warning")
            severity = (
                IssueSeverity.ERROR if severity_str == "error" else IssueSeverity.WARNING
            )

            issues.append(
                ProofreadIssueDTO(
                    category=IssueCategory.SENSITIVE_WORD,
                    severity=severity,
                    original_text=word,
                    suggested_text="***",
                    description=f"检测到{self.category_name_map.get(category, '敏感')}词汇：'{word}'",
                    position_start=pos,
                    position_end=pos + len(word),
                    line_number=line_num,
                    context=text[ctx_start:ctx_end],
                    rule_id=f"sensitive_{category}",
                    confidence=0.95,
                )
            )

        logger.info(f"敏感词检测完成，发现 {len(issues)} 个问题")
        return issues

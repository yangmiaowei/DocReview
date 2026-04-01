"""
文本处理工具函数
"""
import re
from typing import Optional


def count_chars(text: str) -> int:
    """统计字符数（不含空白字符）"""
    return len(re.sub(r"\s", "", text))


def count_words(text: str) -> int:
    """统计词数（中文按字计，英文按词计）"""
    # 中文字符数
    cn_chars = len(re.findall(r"[\u4e00-\u9fa5]", text))
    # 英文单词数
    en_words = len(re.findall(r"[a-zA-Z]+", text))
    return cn_chars + en_words


def get_line_number(text: str, position: int) -> int:
    """根据字符位置获取行号"""
    return text[:position].count("\n") + 1


def get_context(
    text: str, start: int, end: int, context_size: int = 20
) -> str:
    """获取问题上下文"""
    ctx_start = max(0, start - context_size)
    ctx_end = min(len(text), end + context_size)
    return text[ctx_start:ctx_end]


def normalize_text(text: str) -> str:
    """文本规范化：统一换行符，去除零宽字符"""
    # 统一换行符
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # 移除零宽字符
    text = re.sub(r"[\u200b\u200c\u200d\ufeff\u00ad]", "", text)
    return text


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """截断文本"""
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix

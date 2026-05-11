"""
插件模型包
每个插件独立的数据库模型
"""
from app.models.plugins.typo import TypoRule
from app.models.plugins.political import PoliticalRule, PoliticalPrompt
from app.models.plugins.grammar import GrammarRule
from app.models.plugins.punctuation import PunctuationRule
from app.models.plugins.collocation import CollocationRule, CollocationPrompt
from app.models.plugins.ideology import IdeologyPrompt
from app.models.plugins.knowledge import KnowledgePrompt
from app.models.plugins.sensitive_word import SensitiveWord

__all__ = [
    "TypoRule",
    "PoliticalRule",
    "PoliticalPrompt",
    "GrammarRule",
    "PunctuationRule",
    "CollocationRule",
    "CollocationPrompt",
    "IdeologyPrompt",
    "KnowledgePrompt",
    "SensitiveWord",
]

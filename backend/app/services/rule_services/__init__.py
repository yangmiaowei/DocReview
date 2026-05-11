"""
规则服务包
每个插件独立的规则管理服务
"""
from app.services.rule_services.typo_service import TypoRuleService
from app.services.rule_services.political_service import PoliticalRuleService
from app.services.rule_services.grammar_service import GrammarRuleService
from app.services.rule_services.punctuation_service import PunctuationRuleService
from app.services.rule_services.collocation_service import CollocationRuleService
from app.services.rule_services.ideology_service import IdeologyRuleService
from app.services.rule_services.knowledge_service import KnowledgeRuleService
from app.services.rule_services.sensitive_word_service import SensitiveWordService

__all__ = [
    "TypoRuleService",
    "PoliticalRuleService",
    "GrammarRuleService",
    "PunctuationRuleService",
    "CollocationRuleService",
    "IdeologyRuleService",
    "KnowledgeRuleService",
    "SensitiveWordService",
]

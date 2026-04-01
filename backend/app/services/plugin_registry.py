"""
插件注册表
负责注册和管理所有校对插件
"""
from app.core.logging import get_logger
from app.services.pipeline import pipeline_engine

logger = get_logger(__name__)


def register_all_plugins() -> None:
    """注册所有校对插件"""
    from app.services.plugins.typo_plugin import TypoPlugin
    from app.services.plugins.punctuation_plugin import PunctuationPlugin
    from app.services.plugins.grammar_plugin import GrammarPlugin
    from app.services.plugins.sensitive_word_plugin import SensitiveWordPlugin
    from app.services.plugins.knowledge_plugin import KnowledgePlugin
    from app.services.plugins.collocation_plugin import CollocationPlugin
    from app.services.plugins.political_plugin import PoliticalPlugin
    from app.services.plugins.ideology_plugin import IdeologyPlugin

    # 传统校对插件（优先级较高，先执行）
    pipeline_engine.register_plugin(TypoPlugin(), priority=10)
    pipeline_engine.register_plugin(GrammarPlugin(), priority=20)
    pipeline_engine.register_plugin(PunctuationPlugin(), priority=30)
    pipeline_engine.register_plugin(SensitiveWordPlugin(), priority=40)

    # AI 校对插件（优先级较低，后执行）
    pipeline_engine.register_plugin(KnowledgePlugin(), priority=50)
    pipeline_engine.register_plugin(CollocationPlugin(), priority=60)
    pipeline_engine.register_plugin(PoliticalPlugin(), priority=70)
    pipeline_engine.register_plugin(IdeologyPlugin(), priority=80)

    logger.info(f"共注册 {len(pipeline_engine.list_plugins())} 个校对插件")

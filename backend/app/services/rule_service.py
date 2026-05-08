"""
规则管理服务
从数据库加载插件规则、提示词和敏感词
"""
from functools import lru_cache
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.models import PluginRule, PluginPrompt, SensitiveWord

logger = get_logger(__name__)


class RuleService:
    """规则管理服务"""

    _instance: Optional["RuleService"] = None
    _cache_ttl: int = 300

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

    def get_rules_by_plugin(
        self, plugin_name: str, rule_type: Optional[str] = None
    ) -> list[PluginRule]:
        """获取插件的规则列表"""
        with SessionLocal() as session:
            query = select(PluginRule).where(
                PluginRule.plugin_name == plugin_name,
                PluginRule.enabled == True,
            )
            if rule_type:
                query = query.where(PluginRule.rule_type == rule_type)
            query = query.order_by(PluginRule.created_at)
            result = session.execute(query)
            return list(result.scalars().all())

    def get_prompt_by_plugin(self, plugin_name: str) -> Optional[str]:
        """获取插件的系统提示词"""
        with SessionLocal() as session:
            query = select(PluginPrompt).where(
                PluginPrompt.plugin_name == plugin_name,
                PluginPrompt.enabled == True,
            )
            result = session.execute(query)
            prompt = result.scalar_one_or_none()
            return prompt.system_prompt if prompt else None

    def get_sensitive_words(self) -> dict[str, list[str]]:
        """获取所有敏感词，按类别分组"""
        with SessionLocal() as session:
            query = select(SensitiveWord).where(SensitiveWord.enabled == True)
            result = session.execute(query)
            words = result.scalars().all()

            grouped: dict[str, list[str]] = {}
            for word in words:
                if word.category not in grouped:
                    grouped[word.category] = []
                grouped[word.category].append(word.word)
            return grouped

    def get_sensitive_words_by_category(self, category: str) -> list[str]:
        """获取指定类别的敏感词"""
        with SessionLocal() as session:
            query = select(SensitiveWord).where(
                SensitiveWord.category == category,
                SensitiveWord.enabled == True,
            )
            result = session.execute(query)
            return [w.word for w in result.scalars().all()]

    def create_rule(
        self,
        plugin_name: str,
        rule_type: str,
        pattern: str,
        replacement: Optional[str] = None,
        description: Optional[str] = None,
        severity: str = "warning",
        confidence: float = 0.8,
        category: Optional[str] = None,
        metadata: Optional[dict] = None,
    ) -> PluginRule:
        """创建规则"""
        with SessionLocal() as session:
            rule = PluginRule(
                plugin_name=plugin_name,
                rule_type=rule_type,
                pattern=pattern,
                replacement=replacement,
                description=description,
                severity=severity,
                confidence=confidence,
                category=category,
                metadata=metadata,
            )
            session.add(rule)
            session.commit()
            session.refresh(rule)
            logger.info(f"创建规则: {plugin_name}.{rule_type} - {pattern}")
            return rule

    def update_rule(self, rule_id: str, **kwargs) -> Optional[PluginRule]:
        """更新规则"""
        from uuid import UUID

        with SessionLocal() as session:
            query = select(PluginRule).where(PluginRule.id == UUID(rule_id))
            result = session.execute(query)
            rule = result.scalar_one_or_none()
            if not rule:
                return None

            for key, value in kwargs.items():
                if hasattr(rule, key):
                    setattr(rule, key, value)
            session.commit()
            session.refresh(rule)
            logger.info(f"更新规则: {rule_id}")
            return rule

    def delete_rule(self, rule_id: str) -> bool:
        """删除规则"""
        from uuid import UUID

        with SessionLocal() as session:
            query = select(PluginRule).where(PluginRule.id == UUID(rule_id))
            result = session.execute(query)
            rule = result.scalar_one_or_none()
            if not rule:
                return False
            session.delete(rule)
            session.commit()
            logger.info(f"删除规则: {rule_id}")
            return True

    def create_sensitive_word(
        self,
        word: str,
        category: str,
        severity: str = "error",
        source: Optional[str] = None,
    ) -> SensitiveWord:
        """创建敏感词"""
        with SessionLocal() as session:
            sw = SensitiveWord(
                word=word, category=category, severity=severity, source=source
            )
            session.add(sw)
            session.commit()
            session.refresh(sw)
            logger.info(f"创建敏感词: {word} ({category})")
            return sw

    def delete_sensitive_word(self, word_id: str) -> bool:
        """删除敏感词"""
        from uuid import UUID

        with SessionLocal() as session:
            query = select(SensitiveWord).where(SensitiveWord.id == UUID(word_id))
            result = session.execute(query)
            sw = result.scalar_one_or_none()
            if not sw:
                return False
            session.delete(sw)
            session.commit()
            logger.info(f"删除敏感词: {word_id}")
            return True

    def create_prompt(
        self,
        plugin_name: str,
        system_prompt: str,
        description: Optional[str] = None,
        version: Optional[str] = None,
    ) -> PluginPrompt:
        """创建或更新插件提示词"""
        with SessionLocal() as session:
            query = select(PluginPrompt).where(PluginPrompt.plugin_name == plugin_name)
            result = session.execute(query)
            prompt = result.scalar_one_or_none()

            if prompt:
                prompt.system_prompt = system_prompt
                prompt.description = description
                prompt.version = version
            else:
                prompt = PluginPrompt(
                    plugin_name=plugin_name,
                    system_prompt=system_prompt,
                    description=description,
                    version=version,
                )
                session.add(prompt)
            session.commit()
            session.refresh(prompt)
            logger.info(f"创建/更新提示词: {plugin_name}")
            return prompt


rule_service = RuleService()

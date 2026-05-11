"""
敏感词过滤插件规则服务
"""
from typing import Optional
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.plugins.sensitive_word import SensitiveWord

logger = get_logger(__name__)


class SensitiveWordService:
    """敏感词规则服务"""

    def get_all_words(self) -> dict[str, list[str]]:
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

    def get_words_by_category(self, category: str) -> list[str]:
        """获取指定类别的敏感词"""
        with SessionLocal() as session:
            query = select(SensitiveWord).where(
                SensitiveWord.category == category,
                SensitiveWord.enabled == True,
            )
            result = session.execute(query)
            return [w.word for w in result.scalars().all()]

    def create_word(
        self,
        word: str,
        category: str,
        severity: str = "error",
        source: Optional[str] = None,
    ) -> SensitiveWord:
        """创建敏感词"""
        with SessionLocal() as session:
            sw = SensitiveWord(
                word=word,
                category=category,
                severity=severity,
                source=source,
            )
            session.add(sw)
            session.commit()
            session.refresh(sw)
            logger.info(f"创建敏感词: {word} ({category})")
            return sw

    def delete_word(self, word_id: str) -> bool:
        """删除敏感词"""
        with SessionLocal() as session:
            query = select(SensitiveWord).where(SensitiveWord.id == word_id)
            result = session.execute(query)
            sw = result.scalar_one_or_none()
            if not sw:
                return False
            session.delete(sw)
            session.commit()
            logger.info(f"删除敏感词: {word_id}")
            return True


sensitive_word_service = SensitiveWordService()

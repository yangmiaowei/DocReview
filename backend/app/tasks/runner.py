"""
任务执行器 - 统一的任务执行入口
确保所有异常都能正确更新任务状态
"""
import logging
from datetime import datetime, timezone
from typing import Callable, Coroutine, Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.models.models import ProofreadTask, TaskStatus

logger = logging.getLogger(__name__)


def _create_task_session_factory():
    """
    为 Celery 任务创建独立的 engine 和 session factory。

    全局的 engine/session_factory 绑定在 FastAPI 的 event loop 上，
    而 Celery worker 每次执行任务都会创建新的 event loop，
    导致连接池中的连接绑定在旧 loop 上，复用时报错:
    "got Future attached to a different loop"。

    因此每次任务执行时创建独立的 engine，确保连接池与当前 loop 匹配。
    """
    task_engine = create_async_engine(
        settings.DATABASE_URL,
        pool_size=5,
        max_overflow=5,
        echo=settings.DEBUG,
    )
    task_session_factory = async_sessionmaker(
        task_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    return task_engine, task_session_factory


async def update_heartbeat(task_id: str, session_factory: async_sessionmaker):
    """
    更新任务心跳时间

    Args:
        task_id: 任务ID
        session_factory: 数据库会话工厂
    """
    try:
        async with session_factory() as session:
            stmt = select(ProofreadTask).where(ProofreadTask.id == UUID(task_id))
            result = await session.execute(stmt)
            task = result.scalar_one_or_none()

            if task:
                task.last_heartbeat = datetime.now(timezone.utc)
                await session.commit()
            else:
                logger.warning(f"任务 {task_id} 不存在，无法更新心跳")
    except Exception as e:
        logger.error(f"更新心跳时出错: {task_id}, 错误: {e}", exc_info=True)


async def mark_task_failed(
    task_id: str,
    error_message: str,
    session_factory: async_sessionmaker
):
    """
    标记任务为失败状态

    Args:
        task_id: 任务ID
        error_message: 错误信息
        session_factory: 数据库会话工厂
    """
    try:
        async with session_factory() as session:
            stmt = select(ProofreadTask).where(ProofreadTask.id == UUID(task_id))
            result = await session.execute(stmt)
            task = result.scalar_one_or_none()

            if task:
                task.status = TaskStatus.FAILED
                task.error_message = error_message
                task.completed_at = datetime.now(timezone.utc)
                await session.commit()
                logger.info(f"任务 {task_id} 已标记为失败")
            else:
                logger.warning(f"任务 {task_id} 不存在，无法标记失败状态")
    except Exception as e:
        logger.error(f"标记任务失败状态时出错: {task_id}, 错误: {e}", exc_info=True)


async def execute_task(
    task_id: str,
    task_fn: Callable[[async_sessionmaker], Coroutine[Any, Any, Any]]
) -> Any:
    """
    统一的任务执行入口

    所有异步任务都应通过此函数执行，确保：
    1. 异常时正确更新任务状态为 FAILED
    2. 任务结束后清理资源

    Args:
        task_id: 任务ID
        task_fn: 任务执行函数，接收 session_factory 参数

    Returns:
        任务执行结果

    Raises:
        Exception: 任务执行过程中的原始异常
    """
    task_engine, session_factory = _create_task_session_factory()

    try:
        result = await task_fn(session_factory)
        return result
    except Exception as e:
        logger.error(f"任务执行失败: {task_id}, 错误: {e}", exc_info=True)
        await mark_task_failed(task_id, str(e), session_factory)
        raise
    finally:
        await task_engine.dispose()
        logger.debug(f"任务资源已清理: {task_id}")

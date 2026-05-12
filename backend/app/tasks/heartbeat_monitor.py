"""
心跳监控任务 - 检测超时的任务并标记为失败
"""
import asyncio
from datetime import datetime, timezone, timedelta
from logging import getLogger

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings
from app.models.models import ProofreadTask, TaskStatus
from app.tasks.celery_app import celery_app

logger = getLogger(__name__)

TASK_TIMEOUT_MINUTES = 10
HEARTBEAT_TIMEOUT_MINUTES = 5


def _create_monitor_session_factory():
    """为监控任务创建独立的 session factory"""
    monitor_engine = create_async_engine(
        settings.DATABASE_URL,
        pool_size=2,
        max_overflow=2,
        echo=settings.DEBUG,
    )
    monitor_session_factory = async_sessionmaker(
        monitor_engine,
        expire_on_commit=False,
    )
    return monitor_engine, monitor_session_factory


async def check_timeout_tasks():
    """
    检测超时的任务并标记为失败

    超时条件（满足任一）：
    1. 状态为 PROCESSING，且 last_heartbeat 超过 HEARTBEAT_TIMEOUT_MINUTES 未更新
    2. 状态为 PROCESSING，且 started_at 超过 TASK_TIMEOUT_MINUTES（无心跳更新）
    """
    monitor_engine, session_factory = _create_monitor_session_factory()

    try:
        async with session_factory() as session:
            now = datetime.now(timezone.utc)
            heartbeat_timeout = now - timedelta(minutes=HEARTBEAT_TIMEOUT_MINUTES)
            task_timeout = now - timedelta(minutes=TASK_TIMEOUT_MINUTES)

            stmt = select(ProofreadTask).where(
                and_(
                    ProofreadTask.status == TaskStatus.PROCESSING,
                    (
                        (ProofreadTask.last_heartbeat < heartbeat_timeout) |
                        (ProofreadTask.last_heartbeat.is_(None) & (ProofreadTask.started_at < task_timeout))
                    )
                )
            )
            result = await session.execute(stmt)
            timeout_tasks = result.scalars().all()

            if not timeout_tasks:
                logger.debug("没有发现超时任务")
                return

            logger.warning(f"发现 {len(timeout_tasks)} 个超时任务")

            for task in timeout_tasks:
                error_msg = f"任务超时：心跳超时 {HEARTBEAT_TIMEOUT_MINUTES} 分钟"
                if task.last_heartbeat is None:
                    error_msg = f"任务超时：无心跳更新，执行超过 {TASK_TIMEOUT_MINUTES} 分钟"

                task.status = TaskStatus.FAILED
                task.error_message = error_msg
                task.completed_at = now

                logger.warning(
                    f"任务 {task.id} 已标记为失败: {error_msg}, "
                    f"started_at={task.started_at}, last_heartbeat={task.last_heartbeat}"
                )

            await session.commit()

    except Exception as e:
        logger.error(f"检测超时任务时出错: {e}", exc_info=True)
    finally:
        await monitor_engine.dispose()


@asyncio.coroutine
def run_check_timeout_tasks():
    """异步包装器"""
    return check_timeout_tasks()


@celery_app.task(name="app.tasks.heartbeat_monitor.check_timeout_tasks_periodic")
def check_timeout_tasks_periodic():
    """
    Celery Beat 定时任务 - 检测超时任务
    每 60 秒执行一次
    """
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(check_timeout_tasks())
    finally:
        loop.close()

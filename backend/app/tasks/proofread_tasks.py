"""
校对异步任务
"""
import asyncio
import json
from datetime import datetime, timezone
from uuid import UUID

from app.core.logging import get_logger
from app.tasks.celery_app import celery_app

logger = get_logger(__name__)


def _run_async(coro):
    """在 Celery worker 中运行异步函数"""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def _create_task_session_factory():
    """
    为 Celery 任务创建独立的 engine 和 session factory。

    全局的 engine/session_factory 绑定在 FastAPI 的 event loop 上，
    而 Celery worker 每次执行任务都会创建新的 event loop，
    导致连接池中的连接绑定在旧 loop 上，复用时报错:
    "got Future attached to a different loop"。

    因此每次任务执行时创建独立的 engine，确保连接池与当前 loop 匹配。
    """
    from sqlalchemy.ext.asyncio import (
        AsyncSession,
        async_sessionmaker,
        create_async_engine,
    )
    from app.core.config import settings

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


@celery_app.task(bind=True, name="proofread.execute")
def execute_proofread_task(self, task_id: str, text: str, enabled_plugins: list[str] = None):
    """
    执行校对任务
    Args:
        task_id: 校对任务 ID
        text: 待校对文本
        enabled_plugins: 启用的插件列表
    """
    logger.info(f"开始执行校对任务: {task_id}")

    async def _execute():
        from app.models.models import ProofreadTask, ProofreadIssue, TaskStatus
        from app.services.pipeline import pipeline_engine, ProofreadContext
        from app.services.plugin_registry import register_all_plugins

        # 确保插件已注册
        if not pipeline_engine.list_plugins():
            register_all_plugins()

        # 为当前任务创建独立的 engine 和 session factory，避免跨 event loop 复用连接
        task_engine, task_session_factory = _create_task_session_factory()

        task = None  # 预先初始化，防止 except 块中 UnboundLocalError
        try:
            async with task_session_factory() as session:
                try:
                    # 更新任务状态为处理中
                    from sqlalchemy import select
                    stmt = select(ProofreadTask).where(
                        ProofreadTask.id == UUID(task_id)
                    )
                    result = await session.execute(stmt)
                    task = result.scalar_one_or_none()

                    if not task:
                        logger.error(f"任务不存在: {task_id}")
                        return

                    task.status = TaskStatus.PROCESSING
                    task.started_at = datetime.now(timezone.utc)
                    task.celery_task_id = self.request.id
                    await session.commit()

                    # 进度回调 - 通过 Redis 发布
                    def progress_callback(progress: float, message: str):
                        self.update_state(
                            state="PROGRESS",
                            meta={"progress": progress, "message": message},
                        )
                        # 同时通过 Redis pubsub 推送
                        try:
                            import redis
                            from app.core.config import settings
                            r = redis.from_url(settings.REDIS_URL)
                            r.publish(
                                f"proofread:progress:{task_id}",
                                json.dumps({
                                    "task_id": task_id,
                                    "progress": progress,
                                    "message": message,
                                }),
                            )
                        except Exception:
                            pass

                    # 执行校对管道
                    context = ProofreadContext(
                        text=text,
                        document_id=str(task.document_id),
                        task_id=task_id,
                        progress_callback=progress_callback,
                    )

                    context = await pipeline_engine.execute(
                        context, enabled_plugins=enabled_plugins
                    )

                    # 保存校对结果
                    error_count = 0
                    warning_count = 0

                    for issue_dto in context.issues:
                        issue = ProofreadIssue(
                            task_id=UUID(task_id),
                            category=issue_dto.category,
                            severity=issue_dto.severity,
                            position_start=issue_dto.position_start,
                            position_end=issue_dto.position_end,
                            line_number=issue_dto.line_number,
                            context=issue_dto.context,
                            original_text=issue_dto.original_text,
                            suggested_text=issue_dto.suggested_text,
                            description=issue_dto.description,
                            rule_id=issue_dto.rule_id,
                            plugin_name=issue_dto.plugin_name,
                            confidence=issue_dto.confidence,
                        )
                        session.add(issue)

                        if issue_dto.severity.value == "error":
                            error_count += 1
                        elif issue_dto.severity.value == "warning":
                            warning_count += 1

                    # 更新任务状态为已完成
                    task.status = TaskStatus.COMPLETED
                    task.completed_at = datetime.now(timezone.utc)
                    task.progress = 100.0
                    task.total_issues = len(context.issues)
                    task.error_count = error_count
                    task.warning_count = warning_count
                    await session.commit()

                    logger.info(
                        f"校对任务完成: {task_id}, 共发现 {len(context.issues)} 个问题"
                    )

                    # 发送完成通知
                    progress_callback(100.0, "校对完成")

                    return {
                        "task_id": task_id,
                        "total_issues": len(context.issues),
                        "error_count": error_count,
                        "warning_count": warning_count,
                    }

                except Exception as e:
                    logger.error(f"校对任务执行失败: {task_id}, 错误: {e}", exc_info=True)
                    if task is not None:
                        task.status = TaskStatus.FAILED
                        task.error_message = str(e)
                        task.completed_at = datetime.now(timezone.utc)
                        await session.commit()
                    raise
        finally:
            # 任务结束后释放独立 engine 的连接池，防止连接泄漏
            await task_engine.dispose()

    return _run_async(_execute())

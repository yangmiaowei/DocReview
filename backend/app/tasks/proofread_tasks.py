"""
校对异步任务
"""
import asyncio
import json
from datetime import datetime, timezone
from typing import List
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.core.logging import get_logger
from app.models.models import ProofreadTask, ProofreadIssue, TaskStatus, IssueSeverity
from app.services.pipeline import ProofreadContext, ProofreadIssueDTO
from app.services.plugin_registry import register_all_plugins, load_plugin_configs_from_db
from app.tasks.celery_app import celery_app
from app.tasks.runner import execute_task, update_heartbeat

logger = get_logger(__name__)


def _run_async(coro):
    """在 Celery worker 中运行异步函数"""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def _deduplicate_issues(issues: List[ProofreadIssueDTO]) -> List[ProofreadIssueDTO]:
    """
    去重并合并重叠的 issues

    策略：
    1. 完全相同位置的 issues：保留置信度最高的
    2. 部分重叠的 issues：保留范围更大或置信度更高的
    3. 无重叠的 issues：保留
    """
    if not issues:
        return issues

    valid_issues = [
        i for i in issues
        if i.position_start is not None and i.position_end is not None
    ]
    no_pos_issues = [
        i for i in issues
        if i.position_start is None or i.position_end is None
    ]

    if not valid_issues:
        return issues

    valid_issues.sort(key=lambda x: (x.position_start, -(x.position_end - x.position_start)))

    deduplicated = []

    for current in valid_issues:
        if not deduplicated:
            deduplicated.append(current)
            continue

        last = deduplicated[-1]

        if current.position_start < last.position_end:
            current_len = current.position_end - current.position_start
            last_len = last.position_end - last.position_start

            should_replace = False

            if current_len > last_len:
                should_replace = True
            elif current_len == last_len and current.confidence > last.confidence:
                should_replace = True
            elif current.severity == IssueSeverity.ERROR and last.severity != IssueSeverity.ERROR:
                should_replace = True

            if should_replace:
                deduplicated[-1] = current
        else:
            deduplicated.append(current)

    result = deduplicated + no_pos_issues
    logger.info(f"Issue 去重：原始 {len(issues)} 个，去重后 {len(result)} 个")

    return result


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

    async def run_pipeline(session_factory: async_sessionmaker):
        from app.services.pipeline import pipeline_engine

        if not pipeline_engine.list_plugins():
            register_all_plugins()

        async with session_factory() as session:
            await load_plugin_configs_from_db(session)

        async with session_factory() as session:
            stmt = select(ProofreadTask).where(ProofreadTask.id == UUID(task_id))
            result = await session.execute(stmt)
            task = result.scalar_one_or_none()

            if not task:
                logger.error(f"任务不存在: {task_id}")
                raise ValueError(f"任务不存在: {task_id}")

            task.status = TaskStatus.PROCESSING
            task.started_at = datetime.now(timezone.utc)
            task.last_heartbeat = datetime.now(timezone.utc)
            task.celery_task_id = self.request.id
            await session.commit()

        def progress_callback(progress: float, message: str):
            self.update_state(
                state="PROGRESS",
                meta={"progress": progress, "message": message},
            )
            
            try:
                loop = asyncio.get_event_loop()
                loop.create_task(update_heartbeat(task_id, session_factory))
            except Exception:
                pass
            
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

        context = ProofreadContext(
            text=text,
            document_id=str(task.document_id),
            task_id=task_id,
            progress_callback=progress_callback,
        )

        context = await pipeline_engine.execute(
            context, enabled_plugins=enabled_plugins
        )

        deduplicated_issues = _deduplicate_issues(context.issues)

        async with session_factory() as session:
            error_count = 0
            warning_count = 0

            for issue_dto in deduplicated_issues:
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

                if issue_dto.severity == IssueSeverity.ERROR:
                    error_count += 1
                elif issue_dto.severity == IssueSeverity.WARNING:
                    warning_count += 1

            stmt = select(ProofreadTask).where(ProofreadTask.id == UUID(task_id))
            result = await session.execute(stmt)
            task = result.scalar_one_or_none()

            if task:
                task.status = TaskStatus.COMPLETED
                task.completed_at = datetime.now(timezone.utc)
                task.progress = 100.0
                task.total_issues = len(deduplicated_issues)
                task.error_count = error_count
                task.warning_count = warning_count
                await session.commit()

        logger.info(
            f"校对任务完成: {task_id}, 共发现 {len(deduplicated_issues)} 个问题"
        )

        progress_callback(100.0, "校对完成")

        return {
            "task_id": task_id,
            "total_issues": len(context.issues),
            "error_count": error_count,
            "warning_count": warning_count,
        }

    return _run_async(execute_task(task_id, run_pipeline))

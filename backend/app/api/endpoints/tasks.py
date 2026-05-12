"""
校对任务 API
"""
import os
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.logging import get_logger
from app.models.models import (
    Document,
    ProofreadTask,
    ProofreadIssue,
    TaskStatus,
    IssueAction,
)
from app.schemas.schemas import (
    TaskCreateRequest,
    TaskCreateFromTextRequest,
    TaskResponse,
    TaskDetailResponse,
    TaskListResponse,
    IssueResponse,
    IssueActionRequest,
    IssueEditRequest,
    IssueBatchActionRequest,
    TaskStatistics,
)
from app.tasks.proofread_tasks import execute_proofread_task
from app.tasks.celery_app import celery_app

logger = get_logger(__name__)
router = APIRouter(prefix="/tasks", tags=["校对任务"])


@router.post(
    "",
    response_model=TaskResponse,
    summary="创建校对任务",
    description="基于已上传文档创建校对任务",
)
async def create_task(
    request: TaskCreateRequest,
    db: AsyncSession = Depends(get_db),
):
    """创建校对任务"""
    # 验证文档存在
    stmt = select(Document).where(Document.id == request.document_id)
    result = await db.execute(stmt)
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    if not doc.content:
        raise HTTPException(status_code=400, detail="文档内容为空")

    # 创建任务
    task = ProofreadTask(
        document_id=doc.id,
        enabled_plugins=request.enabled_plugins,
        plugin_config=request.plugin_config,
    )
    db.add(task)
    await db.commit()

    # 提交异步任务（必须在 commit 之后，否则 worker 查不到这条记录）
    celery_task = execute_proofread_task.delay(
        task_id=str(task.id),
        text=doc.content,
        enabled_plugins=request.enabled_plugins,
    )
    task.celery_task_id = celery_task.id
    await db.commit()

    logger.info(f"校对任务创建成功: {task.id}")
    return TaskResponse.model_validate(task)


@router.post(
    "/text",
    response_model=TaskResponse,
    summary="直接文本校对",
    description="直接提交文本进行校对，无需先上传文档",
)
async def create_text_task(
    request: TaskCreateFromTextRequest,
    db: AsyncSession = Depends(get_db),
):
    """直接文本校对"""
    # 创建临时文档
    doc = Document(
        filename="直接输入文本",
        file_type="txt",
        file_size=len(request.text.encode("utf-8")),
        content=request.text,
        char_count=len(request.text),
    )
    db.add(doc)
    await db.flush()

    # 创建任务
    task = ProofreadTask(
        document_id=doc.id,
        enabled_plugins=request.enabled_plugins,
        plugin_config=request.plugin_config,
    )
    db.add(task)
    await db.commit()

    # 提交异步任务（必须在 commit 之后，否则 worker 查不到这条记录）
    celery_task = execute_proofread_task.delay(
        task_id=str(task.id),
        text=request.text,
        enabled_plugins=request.enabled_plugins,
    )
    task.celery_task_id = celery_task.id
    await db.commit()

    logger.info(f"文本校对任务创建成功: {task.id}")
    return TaskResponse.model_validate(task)


@router.get(
    "",
    response_model=TaskListResponse,
    summary="获取任务列表",
)
async def list_tasks(
    status: Optional[TaskStatus] = Query(None, description="按状态筛选"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """获取校对任务列表"""
    stmt = select(ProofreadTask).where(ProofreadTask.deleted_at.is_(None)).order_by(ProofreadTask.created_at.desc())
    count_stmt = select(func.count(ProofreadTask.id)).where(ProofreadTask.deleted_at.is_(None))

    if status:
        stmt = stmt.where(ProofreadTask.status == status)
        count_stmt = count_stmt.where(ProofreadTask.status == status)

    # 总数
    total_result = await db.execute(count_stmt)
    total = total_result.scalar() or 0

    # 分页
    stmt = stmt.offset(skip).limit(limit)
    result = await db.execute(stmt)
    tasks = result.scalars().all()

    return TaskListResponse(
        total=total,
        items=[TaskResponse.model_validate(t) for t in tasks],
    )


@router.get(
    "/{task_id}",
    response_model=TaskDetailResponse,
    summary="获取任务详情",
)
async def get_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """获取校对任务详情，包含所有校对问题和文档内容"""
    stmt = (
        select(ProofreadTask)
        .options(selectinload(ProofreadTask.issues))
        .where(ProofreadTask.id == task_id)
        .where(ProofreadTask.deleted_at.is_(None))
    )
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在或已被删除")

    doc_stmt = select(Document).where(Document.id == task.document_id)
    doc_result = await db.execute(doc_stmt)
    doc = doc_result.scalar_one_or_none()

    return TaskDetailResponse(
        **TaskResponse.model_validate(task).model_dump(),
        document_content=doc.content if doc else None,
        issues=[IssueResponse.model_validate(i) for i in task.issues],
    )


@router.post(
    "/{task_id}/confirm",
    response_model=TaskResponse,
    summary="确认校对结果",
)
async def confirm_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """确认校对结果（状态：已完成 → 已确认）"""
    stmt = select(ProofreadTask).where(
        ProofreadTask.id == task_id,
        ProofreadTask.deleted_at.is_(None),
    )
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在或已被删除")

    if task.status != TaskStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail=f"只有已完成的任务才能确认，当前状态: {task.status.value}",
        )

    task.status = TaskStatus.CONFIRMED
    await db.flush()

    return TaskResponse.model_validate(task)


@router.delete(
    "/{task_id}",
    status_code=204,
    summary="删除校对任务",
    description="软删除任务及其关联数据",
)
async def delete_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """删除校对任务（软删除）"""
    stmt = select(ProofreadTask).where(ProofreadTask.id == task_id)
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    if task.deleted_at:
        raise HTTPException(status_code=400, detail="任务已被删除")

    if task.status == TaskStatus.PROCESSING and task.celery_task_id:
        try:
            celery_app.control.revoke(task.celery_task_id, terminate=True)
            logger.info(f"已撤销 Celery 任务: {task.celery_task_id}")
        except Exception as e:
            logger.warning(f"撤销 Celery 任务失败: {e}")

    task.deleted_at = datetime.now(timezone.utc)
    await db.commit()

    logger.info(f"任务已删除: {task_id}")


@router.get(
    "/{task_id}/statistics",
    response_model=TaskStatistics,
    summary="获取任务统计",
)
async def get_task_statistics(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """获取校对任务统计信息"""
    stmt = (
        select(ProofreadTask)
        .options(selectinload(ProofreadTask.issues))
        .where(ProofreadTask.id == task_id)
        .where(ProofreadTask.deleted_at.is_(None))
    )
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在或已被删除")

    issues_by_category = {}
    issues_by_severity = {}
    accepted = 0
    ignored = 0
    false_positive = 0

    for issue in task.issues:
        cat = issue.category.value
        sev = issue.severity.value
        issues_by_category[cat] = issues_by_category.get(cat, 0) + 1
        issues_by_severity[sev] = issues_by_severity.get(sev, 0) + 1

        if issue.action == IssueAction.ACCEPTED:
            accepted += 1
        elif issue.action == IssueAction.IGNORED:
            ignored += 1
        elif issue.action == IssueAction.FALSE_POSITIVE:
            false_positive += 1

    return TaskStatistics(
        total_tasks=1,
        completed_tasks=1 if task.status in (TaskStatus.COMPLETED, TaskStatus.CONFIRMED) else 0,
        total_issues=len(task.issues),
        issues_by_category=issues_by_category,
        issues_by_severity=issues_by_severity,
        accepted_count=accepted,
        ignored_count=ignored,
        false_positive_count=false_positive,
    )


# ==================== 问题操作 ====================


@router.put(
    "/{task_id}/issues/{issue_id}/action",
    response_model=IssueResponse,
    summary="操作单个校对问题",
    description="对校对问题进行采纳/忽略/标记误报操作",
)
async def update_issue_action(
    task_id: uuid.UUID,
    issue_id: uuid.UUID,
    request: IssueActionRequest,
    db: AsyncSession = Depends(get_db),
):
    """操作单个校对问题"""
    task_stmt = select(ProofreadTask.id).where(
        ProofreadTask.id == task_id,
        ProofreadTask.deleted_at.is_(None),
    )
    task_result = await db.execute(task_stmt)
    if not task_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="任务不存在或已被删除")

    stmt = select(ProofreadIssue).where(
        ProofreadIssue.id == issue_id,
        ProofreadIssue.task_id == task_id,
    )
    result = await db.execute(stmt)
    issue = result.scalar_one_or_none()

    if not issue:
        raise HTTPException(status_code=404, detail="问题不存在")

    issue.action = request.action
    if request.comment:
        issue.user_comment = request.comment
    await db.flush()

    return IssueResponse.model_validate(issue)


@router.put(
    "/{task_id}/issues/batch-action",
    summary="批量操作校对问题",
)
async def batch_update_issue_action(
    task_id: uuid.UUID,
    request: IssueBatchActionRequest,
    db: AsyncSession = Depends(get_db),
):
    """批量操作校对问题"""
    task_stmt = select(ProofreadTask.id).where(
        ProofreadTask.id == task_id,
        ProofreadTask.deleted_at.is_(None),
    )
    task_result = await db.execute(task_stmt)
    if not task_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="任务不存在或已被删除")

    stmt = select(ProofreadIssue).where(
        ProofreadIssue.task_id == task_id,
        ProofreadIssue.id.in_(request.issue_ids),
    )
    result = await db.execute(stmt)
    issues = result.scalars().all()

    if not issues:
        raise HTTPException(status_code=404, detail="未找到匹配的问题")

    updated = 0
    for issue in issues:
        issue.action = request.action
        if request.comment:
            issue.user_comment = request.comment
        updated += 1

    await db.flush()
    return {"message": f"已更新 {updated} 个问题", "updated_count": updated}


@router.get(
    "/{task_id}/issues",
    response_model=list[IssueResponse],
    summary="获取任务的校对问题列表",
)
async def list_task_issues(
    task_id: uuid.UUID,
    category: Optional[str] = Query(None, description="按分类筛选"),
    severity: Optional[str] = Query(None, description="按严重程度筛选"),
    action: Optional[str] = Query(None, description="按操作状态筛选"),
    db: AsyncSession = Depends(get_db),
):
    """获取任务的校对问题列表（支持筛选）"""
    task_stmt = select(ProofreadTask.id).where(
        ProofreadTask.id == task_id,
        ProofreadTask.deleted_at.is_(None),
    )
    task_result = await db.execute(task_stmt)
    if not task_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="任务不存在或已被删除")

    stmt = select(ProofreadIssue).where(ProofreadIssue.task_id == task_id)

    if category:
        stmt = stmt.where(ProofreadIssue.category == category)
    if severity:
        stmt = stmt.where(ProofreadIssue.severity == severity)
    if action:
        stmt = stmt.where(ProofreadIssue.action == action)

    stmt = stmt.order_by(ProofreadIssue.position_start.asc().nullslast())
    result = await db.execute(stmt)
    issues = result.scalars().all()

    return [IssueResponse.model_validate(i) for i in issues]


@router.put(
    "/{task_id}/issues/{issue_id}/edit",
    response_model=IssueResponse,
    summary="编辑校对问题",
    description="用户自定义编辑问题的修改文本",
)
async def edit_issue(
    task_id: uuid.UUID,
    issue_id: uuid.UUID,
    request: IssueEditRequest,
    db: AsyncSession = Depends(get_db),
):
    """编辑校对问题"""
    task_stmt = select(ProofreadTask.id).where(
        ProofreadTask.id == task_id,
        ProofreadTask.deleted_at.is_(None),
    )
    task_result = await db.execute(task_stmt)
    if not task_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="任务不存在或已被删除")

    stmt = select(ProofreadIssue).where(
        ProofreadIssue.id == issue_id,
        ProofreadIssue.task_id == task_id,
    )
    result = await db.execute(stmt)
    issue = result.scalar_one_or_none()

    if not issue:
        raise HTTPException(status_code=404, detail="问题不存在")

    issue.action = IssueAction.EDITED
    issue.edited_text = request.edited_text
    await db.flush()

    return IssueResponse.model_validate(issue)


@router.get(
    "/{task_id}/export",
    summary="导出修改后的文档",
    description="导出应用所有修改后的文档，保持原格式",
)
async def export_document(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """导出修改后的文档"""
    from app.services.exporters.document_exporter import DocumentExporter

    stmt = (
        select(ProofreadTask)
        .options(selectinload(ProofreadTask.issues))
        .where(ProofreadTask.id == task_id)
        .where(ProofreadTask.deleted_at.is_(None))
    )
    result = await db.execute(stmt)
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在或已被删除")

    if task.status not in (TaskStatus.COMPLETED, TaskStatus.CONFIRMED):
        raise HTTPException(
            status_code=400,
            detail="只有已完成或已确认的任务才能导出",
        )

    doc_stmt = select(Document).where(Document.id == task.document_id)
    doc_result = await db.execute(doc_stmt)
    doc = doc_result.scalar_one_or_none()

    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    if not doc.file_path or not os.path.exists(doc.file_path):
        raise HTTPException(status_code=404, detail="原始文件不存在")

    issues = sorted(
        [i for i in task.issues if i.action in (IssueAction.ACCEPTED, IssueAction.EDITED)],
        key=lambda x: x.position_start or 0,
        reverse=True,
    )

    try:
        exporter = DocumentExporter()
        output_path = await exporter.export(doc.file_path, doc.content, issues)
    except Exception as e:
        logger.error(f"导出文档失败: {e}")
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")

    filename = os.path.splitext(doc.filename)[0] + "_校对后" + os.path.splitext(doc.file_path)[1]

    return FileResponse(
        path=output_path,
        filename=filename,
        media_type="application/octet-stream",
    )

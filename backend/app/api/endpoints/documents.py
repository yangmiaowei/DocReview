"""
文档管理 API
"""
import os
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, UploadFile, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.logging import get_logger
from app.models.models import Document
from app.schemas.schemas import DocumentUploadResponse, DocumentDetail, ErrorResponse
from app.services.parsers.document_parser import DocumentParserFactory

logger = get_logger(__name__)
router = APIRouter(prefix="/documents", tags=["文档管理"])


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    summary="上传文档",
    description="上传文档文件，支持 .docx、.pdf、.txt、.md 格式",
)
async def upload_document(
    file: UploadFile = File(..., description="文档文件"),
    db: AsyncSession = Depends(get_db),
):
    """上传文档并解析内容"""
    # 验证文件格式
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名不能为空")

    ext = os.path.splitext(file.filename)[1].lower()
    supported = DocumentParserFactory.supported_formats()
    if ext not in supported:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式: {ext}，支持: {', '.join(supported)}",
        )

    # 读取文件内容
    content = await file.read()
    file_size = len(content)

    # 验证文件大小
    max_size = settings.MAX_DOCUMENT_SIZE_MB * 1024 * 1024
    if file_size > max_size:
        raise HTTPException(
            status_code=400,
            detail=f"文件大小超过限制 ({settings.MAX_DOCUMENT_SIZE_MB}MB)",
        )

    # 保存文件
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    file_id = str(uuid.uuid4())
    file_path = os.path.join(settings.UPLOAD_DIR, f"{file_id}{ext}")

    with open(file_path, "wb") as f:
        f.write(content)

    # 解析文档
    try:
        text_content = await DocumentParserFactory.parse(file_path)
    except Exception as e:
        os.remove(file_path)
        logger.error(f"文档解析失败: {e}")
        raise HTTPException(status_code=400, detail=f"文档解析失败: {str(e)}")

    char_count = len(text_content)
    if char_count > settings.MAX_DOCUMENT_CHARS:
        logger.warning(f"文档字符数 ({char_count}) 超过限制 ({settings.MAX_DOCUMENT_CHARS})")

    # 创建文档记录
    doc = Document(
        filename=file.filename,
        file_type=ext.lstrip("."),
        file_size=file_size,
        file_path=file_path,
        content=text_content,
        char_count=char_count,
    )
    db.add(doc)
    await db.flush()

    logger.info(f"文档上传成功: {file.filename}, {char_count} 字符")
    return DocumentUploadResponse.model_validate(doc)


@router.get(
    "/{document_id}",
    response_model=DocumentDetail,
    summary="获取文档详情",
)
async def get_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """获取文档详情"""
    stmt = select(Document).where(Document.id == document_id)
    result = await db.execute(stmt)
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    return DocumentDetail.model_validate(doc)


@router.get(
    "",
    response_model=list[DocumentUploadResponse],
    summary="获取文档列表",
)
async def list_documents(
    skip: int = Query(0, ge=0, description="跳过数量"),
    limit: int = Query(20, ge=1, le=100, description="返回数量"),
    db: AsyncSession = Depends(get_db),
):
    """获取文档列表"""
    stmt = (
        select(Document)
        .order_by(Document.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    docs = result.scalars().all()
    return [DocumentUploadResponse.model_validate(doc) for doc in docs]


@router.delete(
    "/{document_id}",
    summary="删除文档",
)
async def delete_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """删除文档及关联的校对任务"""
    stmt = select(Document).where(Document.id == document_id)
    result = await db.execute(stmt)
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    # 删除文件
    if doc.file_path and os.path.exists(doc.file_path):
        os.remove(doc.file_path)

    await db.delete(doc)
    return {"message": "文档已删除"}

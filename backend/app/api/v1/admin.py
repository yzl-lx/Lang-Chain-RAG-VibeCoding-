"""管理后台 API 路由 - 知识库管理 + 统计 + 用户管理"""

import os
import uuid
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies import get_current_admin
from app.models.user import User
from app.models.document import Document, DocumentChunk
from app.schemas.document import (
    DocumentResponse,
    DocumentListResponse,
    DocumentStatusResponse,
    KbStatsResponse,
)
from app.schemas.auth import MessageResponse, UserInfo
from app.config import settings

router = APIRouter(tags=["管理后台"])

# 允许的文件类型
ALLOWED_EXTENSIONS = {"pdf", "txt", "csv", "md", "docx", "markdown"}
MAX_FILE_SIZE = settings.max_upload_size_mb * 1024 * 1024  # 20MB


# ─── 文档管理 ───────────────────────────────────────

@router.get("/admin/documents", response_model=DocumentListResponse)
async def list_documents(
    status: str | None = Query(default=None, description="按状态筛选"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """获取文档列表（管理员）"""
    query = select(Document)
    count_query = select(func.count(Document.id))

    if status:
        query = query.where(Document.status == status)
        count_query = count_query.where(Document.status == status)

    # 总数
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # 分页
    query = query.order_by(desc(Document.created_at)).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    documents = result.scalars().all()

    return DocumentListResponse(
        documents=[
            DocumentResponse(
                id=str(d.id),
                filename=d.filename,
                file_type=d.file_type,
                file_size=d.file_size,
                status=d.status,
                chunk_count=d.chunk_count,
                error_message=d.error_message,
                created_at=d.created_at,
                processed_at=d.processed_at,
            )
            for d in documents
        ],
        total=total,
    )


@router.post("/admin/documents/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """上传文档（管理员）"""
    # 校验文件类型
    filename = file.filename or "unknown"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件类型 .{ext}，仅支持: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    # 确保上传目录存在
    upload_dir = os.path.abspath(settings.upload_dir)
    os.makedirs(upload_dir, exist_ok=True)

    # 保存文件
    file_id = uuid.uuid4()
    save_path = os.path.join(upload_dir, f"{file_id}.{ext}")

    content = await file.read()
    file_size = len(content)

    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"文件大小超过限制 ({settings.max_upload_size_mb}MB)",
        )

    with open(save_path, "wb") as f:
        f.write(content)

    # 创建数据库记录
    document = Document(
        id=file_id,
        filename=filename,
        file_type=ext,
        file_size=file_size,
        file_path=save_path,
        status="pending",
        uploaded_by=admin.id,
    )
    db.add(document)
    await db.commit()  # 提交事务，确保后台任务可见此记录

    # 异步处理文档
    import asyncio
    from app.tasks.document_tasks import process_document_sync
    asyncio.create_task(process_document_sync(str(document.id)))

    return DocumentResponse(
        id=str(document.id),
        filename=document.filename,
        file_type=document.file_type,
        file_size=document.file_size,
        status=document.status,
        chunk_count=document.chunk_count,
        error_message=document.error_message,
        created_at=document.created_at,
        processed_at=document.processed_at,
    )


@router.delete("/admin/documents/{document_id}", response_model=MessageResponse)
async def delete_document(
    document_id: UUID,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """删除文档及向量数据（管理员）"""
    document = await db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="文档不存在")

    # 删除物理文件
    if os.path.exists(document.file_path):
        try:
            os.remove(document.file_path)
        except OSError:
            pass

    await db.delete(document)
    await db.commit()

    return MessageResponse(message="文档已删除")


@router.post("/admin/documents/{document_id}/reprocess", response_model=MessageResponse)
async def reprocess_document(
    document_id: UUID,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """重新处理文档（用于处理失败的文档重试）"""
    document = await db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="文档不存在")

    # 先删除旧分块
    from sqlalchemy import delete
    await db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document_id))
    document.status = "pending"
    document.error_message = None
    await db.commit()

    # 异步重新处理
    import asyncio
    from app.tasks.document_tasks import process_document_sync
    asyncio.create_task(process_document_sync(str(document_id)))

    return MessageResponse(message="已重新提交处理任务")


@router.get("/admin/documents/{document_id}/status", response_model=DocumentStatusResponse)
async def get_document_status(
    document_id: UUID,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """查看文档处理状态"""
    document = await db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="文档不存在")

    return DocumentStatusResponse(
        id=str(document.id),
        filename=document.filename,
        status=document.status,
        chunk_count=document.chunk_count,
        error_message=document.error_message,
    )


# ─── 统计 ───────────────────────────────────────────

@router.get("/admin/stats", response_model=KbStatsResponse)
async def get_stats(
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """知识库统计"""
    # 文档总数
    total_result = await db.execute(select(func.count(Document.id)))
    total_docs = total_result.scalar()

    # 分块总数
    chunks_result = await db.execute(select(func.count(DocumentChunk.id)))
    total_chunks = chunks_result.scalar()

    # 总大小
    size_result = await db.execute(select(func.coalesce(func.sum(Document.file_size), 0)))
    total_size = size_result.scalar()

    # 按状态分布
    status_result = await db.execute(
        select(Document.status, func.count(Document.id)).group_by(Document.status)
    )
    by_status = {row[0]: row[1] for row in status_result.all()}

    # 按类型分布
    type_result = await db.execute(
        select(Document.file_type, func.count(Document.id)).group_by(Document.file_type)
    )
    by_type = {row[0]: row[1] for row in type_result.all()}

    return KbStatsResponse(
        total_documents=total_docs,
        total_chunks=total_chunks,
        total_size_bytes=total_size,
        documents_by_status=by_status,
        documents_by_type=by_type,
    )


# ─── 用户管理 ───────────────────────────────────────

@router.get("/admin/users")
async def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """获取用户列表（管理员）"""
    count_result = await db.execute(select(func.count(User.id)))
    total = count_result.scalar()

    result = await db.execute(
        select(User)
        .order_by(desc(User.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    users = result.scalars().all()

    return {
        "users": [
            UserInfo(
                id=str(u.id),
                username=u.username,
                role=u.role,
                is_active=u.is_active,
            )
            for u in users
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.patch("/admin/users/{user_id}/status", response_model=MessageResponse)
async def toggle_user_status(
    user_id: UUID,
    is_active: bool = Form(...),
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """启用/禁用用户"""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="用户不存在")

    if user.id == admin.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不能禁用自己的账户")

    user.is_active = is_active
    await db.flush()

    return MessageResponse(message=f"用户已{'启用' if is_active else '禁用'}")

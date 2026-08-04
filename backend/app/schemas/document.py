"""文档管理相关 Pydantic 模型"""

from datetime import datetime
from pydantic import BaseModel, Field


class DocumentResponse(BaseModel):
    """文档响应"""
    id: str
    filename: str
    file_type: str
    file_size: int | None = None
    status: str
    chunk_count: int
    error_message: str | None = None
    created_at: datetime
    processed_at: datetime | None = None

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    """文档列表响应"""
    documents: list[DocumentResponse]
    total: int


class DocumentStatusResponse(BaseModel):
    """文档处理状态响应"""
    id: str
    filename: str
    status: str
    chunk_count: int
    error_message: str | None = None


class KbStatsResponse(BaseModel):
    """知识库统计响应"""
    total_documents: int
    total_chunks: int
    total_size_bytes: int
    documents_by_status: dict[str, int]
    documents_by_type: dict[str, int]

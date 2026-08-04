"""聊天相关 Pydantic 模型"""

from datetime import datetime
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """发送问题请求"""
    question: str = Field(..., min_length=1, max_length=2000)


class CitationData(BaseModel):
    """引用数据"""
    chunk_id: str
    document_id: str
    document_name: str
    chunk_text: str
    chunk_index: int
    relevance_score: float


class MessageResponse(BaseModel):
    """消息响应"""
    id: str
    session_id: str
    role: str
    content: str
    token_count: int | None = None
    feedback: str | None = None
    citations: list["CitationData"] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageListResponse(BaseModel):
    """消息列表响应"""
    messages: list[MessageResponse]
    total: int


class FeedbackRequest(BaseModel):
    """反馈请求"""
    feedback: str = Field(..., pattern="^(positive|negative)$")

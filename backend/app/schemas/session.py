"""会话相关 Pydantic 模型"""

from datetime import datetime
from pydantic import BaseModel, Field


class SessionCreateRequest(BaseModel):
    """创建会话请求"""
    title: str = Field(default="新的聊天", max_length=255)


class SessionUpdateRequest(BaseModel):
    """更新会话请求"""
    title: str = Field(..., max_length=255)


class SessionResponse(BaseModel):
    """会话响应"""
    id: str
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SessionListResponse(BaseModel):
    """会话列表响应"""
    sessions: list[SessionResponse]
    total: int

"""测试会话相关 Pydantic 模型的校验逻辑"""

import pytest
from pydantic import ValidationError
from datetime import datetime, timezone

from app.schemas.session import (
    SessionCreateRequest,
    SessionUpdateRequest,
    SessionResponse,
    SessionListResponse,
)


class TestSessionCreateRequest:

    def test_default_title(self):
        """创建会话时默认标题为'新的聊天'"""
        req = SessionCreateRequest()
        assert req.title == "新的聊天"

    def test_custom_title(self):
        """自定义会话标题"""
        req = SessionCreateRequest(title="客户疑问解答")
        assert req.title == "客户疑问解答"

    def test_title_exceeds_max_length(self):
        """标题超过255字符抛出 ValidationError"""
        too_long_title = "a" * 256
        with pytest.raises(ValidationError):
            SessionCreateRequest(title=too_long_title)


class TestSessionUpdateRequest:

    def test_valid_update(self):
        """有效的更新请求"""
        req = SessionUpdateRequest(title="更新后的标题")
        assert req.title == "更新后的标题"

    def test_missing_title(self):
        """缺少 title 字段抛出 ValidationError"""
        with pytest.raises(ValidationError):
            SessionUpdateRequest()


class TestSessionResponse:

    def test_create_session_response(self):
        """创建会话响应"""
        now = datetime.now(timezone.utc)
        resp = SessionResponse(
            id="session-uuid-1",
            title="测试会话",
            created_at=now,
            updated_at=now,
        )
        assert resp.id == "session-uuid-1"
        assert resp.title == "测试会话"


class TestSessionListResponse:

    def test_empty_list(self):
        """空会话列表"""
        resp = SessionListResponse(sessions=[], total=0)
        assert resp.sessions == []
        assert resp.total == 0

    def test_list_with_sessions(self):
        """包含会话的列表"""
        now = datetime.now(timezone.utc)
        sessions = [
            SessionResponse(id="s1", title="会话1", created_at=now, updated_at=now),
            SessionResponse(id="s2", title="会话2", created_at=now, updated_at=now),
        ]
        resp = SessionListResponse(sessions=sessions, total=2)
        assert resp.total == 2
        assert len(resp.sessions) == 2

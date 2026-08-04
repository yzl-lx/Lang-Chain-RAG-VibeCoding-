"""测试聊天相关 Pydantic 模型的校验逻辑"""

import pytest
from pydantic import ValidationError
from datetime import datetime, timezone

from app.schemas.chat import (
    ChatRequest,
    CitationData,
    MessageResponse,
    MessageListResponse,
    FeedbackRequest,
)


class TestChatRequest:

    def test_valid_question(self):
        """有效的问题通过校验"""
        req = ChatRequest(question="这款产品多少钱？")
        assert req.question == "这款产品多少钱？"

    def test_empty_question(self):
        """空问题抛出 ValidationError"""
        with pytest.raises(ValidationError):
            ChatRequest(question="")

    def test_question_exceeds_max_length(self):
        """问题超过2000字符抛出 ValidationError"""
        too_long = "a" * 2001
        with pytest.raises(ValidationError):
            ChatRequest(question=too_long)

    def test_question_at_max_length(self):
        """问题等于2000字符可以通过"""
        at_limit = "a" * 2000
        req = ChatRequest(question=at_limit)
        assert len(req.question) == 2000


class TestCitationData:

    def test_create_citation(self):
        """创建引用数据"""
        citation = CitationData(
            chunk_id="chunk-1",
            document_id="doc-1",
            document_name="商品信息.pdf",
            chunk_text="这款产品售价199元",
            chunk_index=0,
            relevance_score=0.98,
        )
        assert citation.document_name == "商品信息.pdf"
        assert citation.relevance_score == 0.98


class TestMessageResponse:

    def test_create_user_message(self):
        """创建用户消息"""
        now = datetime.now(timezone.utc)
        msg = MessageResponse(
            id="msg-1",
            session_id="session-1",
            role="user",
            content="你好",
            created_at=now,
        )
        assert msg.role == "user"
        assert msg.content == "你好"

    def test_create_assistant_message_with_citations(self):
        """创建含引用的助手消息"""
        now = datetime.now(timezone.utc)
        citation = CitationData(
            chunk_id="c1",
            document_id="d1",
            document_name="手册.pdf",
            chunk_text="退货政策...",
            chunk_index=0,
            relevance_score=0.95,
        )
        msg = MessageResponse(
            id="msg-2",
            session_id="session-1",
            role="assistant",
            content="根据资料 [1]，退货政策如下...",
            token_count=150,
            citations=[citation],
            created_at=now,
        )
        assert msg.role == "assistant"
        assert msg.token_count == 150
        assert len(msg.citations) == 1


class TestFeedbackRequest:

    def test_positive_feedback(self):
        """正面反馈通过校验"""
        req = FeedbackRequest(feedback="positive")
        assert req.feedback == "positive"

    def test_negative_feedback(self):
        """负面反馈通过校验"""
        req = FeedbackRequest(feedback="negative")
        assert req.feedback == "negative"

    def test_invalid_feedback_value(self):
        """非法反馈值抛出 ValidationError"""
        with pytest.raises(ValidationError):
            FeedbackRequest(feedback="neutral")

    def test_empty_feedback(self):
        """空反馈值抛出 ValidationError"""
        with pytest.raises(ValidationError):
            FeedbackRequest(feedback="")

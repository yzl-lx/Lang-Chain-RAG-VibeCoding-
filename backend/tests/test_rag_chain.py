"""测试 RAG Chain 辅助函数 — 格式化对话历史和文档"""

import pytest
from unittest.mock import patch, MagicMock

from app.rag.chain import format_chat_history, format_docs


class TestFormatChatHistory:

    def test_empty_history(self):
        """空对话历史返回提示文本"""
        result = format_chat_history([])
        assert result == "无历史对话"

    def test_single_turn(self):
        """单轮对话格式化"""
        history = [("用户: 你好", "助手: 你好，请问有什么可以帮助你的？")]
        result = format_chat_history(history)
        assert "用户: 你好" in result
        assert "助手: 你好，请问有什么可以帮助你的？" in result

    def test_multiple_turns(self):
        """多轮对话格式化"""
        history = [
            ("问题1", "回答1"),
            ("问题2", "回答2"),
            ("问题3", "回答3"),
        ]
        result = format_chat_history(history)
        assert "问题1" in result
        assert "回答3" in result
        lines = result.split("\n")
        assert len(lines) == 6  # 3 turns * 2 messages each

    def test_last_5_turns_only(self):
        """超过5轮只保留最近5轮"""
        history = [(f"问题{i}", f"回答{i}") for i in range(10)]
        result = format_chat_history(history)
        # 应该只包含最近5轮
        assert "问题0" not in result
        assert "问题5" in result
        assert "问题9" in result

    def test_user_message_only(self):
        """只有用户消息没有助手消息"""
        history = [("用户: 这个问题", "")]
        result = format_chat_history(history)
        assert "用户: 这个问题" in result

    def test_assistant_message_only(self):
        """只有助手消息没有用户消息"""
        history = [("", "助手回答")]
        result = format_chat_history(history)
        assert "助手: 助手回答" in result


class TestFormatDocs:

    def test_format_docs_delegates_to_citation_extractor(self):
        """format_docs 调用 CitationExtractor.build_source_context"""
        mock_docs = [MagicMock(), MagicMock()]

        with patch("app.rag.chain.CitationExtractor.build_source_context") as mock_build:
            mock_build.return_value = "格式化的文档内容"
            result = format_docs(mock_docs)

            mock_build.assert_called_once_with(mock_docs)
            assert result == "格式化的文档内容"

    def test_format_docs_with_empty_list(self):
        """空文档列表"""
        with patch("app.rag.chain.CitationExtractor.build_source_context") as mock_build:
            mock_build.return_value = ""
            result = format_docs([])
            assert result == ""

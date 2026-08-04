"""测试引用提取器的纯函数逻辑"""

import pytest
from app.rag.citation import CitationExtractor


class TestCitationExtractor:
    """CitationExtractor 类单元测试"""

    # ── extract_citation_indices ──

    def test_extract_single_citation(self):
        """提取单个引用编号 [1]"""
        result = CitationExtractor.extract_citation_indices(
            "这款商品的质量非常好 [1]。"
        )
        assert result == [1]

    def test_extract_multiple_citations(self):
        """提取多个引用编号 [1][2][3]"""
        result = CitationExtractor.extract_citation_indices(
            "根据资料 [1] 和用户反馈 [2]，该产品性价比高 [3]。"
        )
        assert result == [1, 2, 3]

    def test_extract_citations_sorted_and_deduplicated(self):
        """引用编号去重并排序"""
        result = CitationExtractor.extract_citation_indices(
            "如 [3] 和 [1] 所示，还有 [3] 再次确认。"
        )
        assert result == [1, 3]

    def test_no_citations_returns_empty(self):
        """没有引用时返回空列表"""
        result = CitationExtractor.extract_citation_indices(
            "这是一段没有引用的纯文本。"
        )
        assert result == []

    def test_extract_handles_multi_digit_numbers(self):
        """支持多位数的引用编号如 [12]"""
        result = CitationExtractor.extract_citation_indices(
            "参考来源 [1] 和 [12]。"
        )
        assert result == [1, 12]

    def test_extract_empty_string_returns_empty(self):
        """边界条件：传入空字符串返回空列表"""
        result = CitationExtractor.extract_citation_indices("")
        assert result == []

    def test_extract_non_citation_text_returns_empty(self):
        """边界条件：传入只包含非引用符号的文本（如"暂无参考资料"）返回空列表"""
        result = CitationExtractor.extract_citation_indices("暂无参考资料")
        assert result == []

    # ── clean_answer ──

    def test_clean_answer_strips_whitespace(self):
        """去掉首尾空白"""
        result = CitationExtractor.clean_answer("  你好 [1]  ")
        assert result == "你好 [1]"

    def test_clean_answer_preserves_inner_content(self):
        """保留中间的内容和格式"""
        result = CitationExtractor.clean_answer("答：商品有货。[1]\n详细请咨询客服。")
        assert result == "答：商品有货。[1]\n详细请咨询客服。"

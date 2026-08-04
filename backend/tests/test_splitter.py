"""测试文本分块和CSV格式化工具"""

import pytest
from app.rag.splitter import get_text_splitter, format_csv_product


class TestGetTextSplitter:

    def test_returns_splitter_instance(self):
        """get_text_splitter 返回 RecursiveCharacterTextSplitter 实例"""
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        splitter = get_text_splitter()
        assert isinstance(splitter, RecursiveCharacterTextSplitter)

    def test_splitter_uses_configured_chunk_size(self):
        """分块器使用配置的 chunk_size"""
        from app.config import settings

        splitter = get_text_splitter()
        assert splitter._chunk_size == settings.chunk_size

    def test_splitter_uses_configured_chunk_overlap(self):
        """分块器使用配置的 chunk_overlap"""
        from app.config import settings

        splitter = get_text_splitter()
        assert splitter._chunk_overlap == settings.chunk_overlap

    def test_splitter_has_chinese_separators(self):
        """分块器包含中文分隔符"""
        splitter = get_text_splitter()
        assert "。" in splitter._separators
        assert "；" in splitter._separators
        assert "！" in splitter._separators
        assert "？" in splitter._separators

    def test_splitter_splits_chinese_text(self):
        """分块器可以正确分割中文文本"""
        splitter = get_text_splitter()
        text = "第一段内容。第二段内容。第三段内容。"
        chunks = splitter.split_text(text)
        assert len(chunks) > 0
        assert all(isinstance(c, str) for c in chunks)


class TestFormatCsvProduct:

    def test_format_single_row(self):
        """格式化单行 CSV 商品数据"""
        row = {"名称": "无线耳机", "价格": "199元", "库存": "100件"}
        result = format_csv_product(row)
        assert "名称: 无线耳机" in result
        assert "价格: 199元" in result
        assert "库存: 100件" in result
        assert " | " in result

    def test_format_empty_row(self):
        """格式化空行"""
        result = format_csv_product({})
        assert result == ""

    def test_format_row_with_single_column(self):
        """单列数据格式化"""
        row = {"产品ID": "P001"}
        result = format_csv_product(row)
        assert result == "产品ID: P001"
        assert " | " not in result

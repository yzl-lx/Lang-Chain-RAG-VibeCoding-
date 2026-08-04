"""测试混合检索器 — RRF 融合算法"""

import pytest
from app.rag.retriever import HybridRetriever


class TestRRFFusion:

    def setup_method(self):
        """创建测试用的 HybridRetriever 实例"""
        self.retriever = HybridRetriever(top_k=10, rrf_k=60)

    def test_empty_results(self):
        """两个搜索结果都为空时返回空列表"""
        result = self.retriever._rrf_fusion([], [])
        assert result == []

    def test_dense_only(self):
        """只有语义搜索结果"""
        dense = [
            {"id": "chunk-1", "content": "内容1", "score": 0.95},
            {"id": "chunk-2", "content": "内容2", "score": 0.85},
        ]
        result = self.retriever._rrf_fusion(dense, [])
        assert len(result) == 2
        assert result[0]["id"] == "chunk-1"

    def test_sparse_only(self):
        """只有关键词搜索结果"""
        sparse = [
            {"id": "chunk-a", "content": "内容A", "score": 0.5},
            {"id": "chunk-b", "content": "内容B", "score": 0.5},
        ]
        result = self.retriever._rrf_fusion([], sparse)
        assert len(result) == 2

    def test_mixed_results_deduplication(self):
        """混合结果去重 — 同一 chunk_id 出现在两路中"""
        dense = [{"id": "chunk-1", "content": "内容1", "score": 0.95}]
        sparse = [{"id": "chunk-1", "content": "内容1", "score": 0.5}]
        result = self.retriever._rrf_fusion(dense, sparse)
        assert len(result) == 1
        assert result[0]["id"] == "chunk-1"

    def test_rrf_scoring_order(self):
        """RRF 融合后排名顺序正确"""
        dense = [
            {"id": "d1", "content": "dense first"},
            {"id": "d2", "content": "dense second"},
        ]
        sparse = [
            {"id": "s1", "content": "sparse first"},
            {"id": "d1", "content": "dense first"},
        ]
        result = self.retriever._rrf_fusion(dense, sparse)
        # d1 在两边都出现，应该排第一（RRF 分数最高）
        assert result[0]["id"] == "d1"

    def test_result_has_combined_score(self):
        """融合结果包含 RRF 分数"""
        dense = [{"id": "chunk-1", "content": "内容"}]
        sparse = [{"id": "chunk-1", "content": "内容"}]
        result = self.retriever._rrf_fusion(dense, sparse)
        assert "score" in result[0]
        assert isinstance(result[0]["score"], float)
        # RRF 分数应该是 2 路排名的倒数之和
        # rank=0 in both: 1/(60+1) + 1/(60+1) = 2/61 ≈ 0.0328

    def test_preserves_metadata(self):
        """保留原始元数据"""
        dense = [{"id": "c1", "content": "测试", "metadata": {"key": "value"}}]
        result = self.retriever._rrf_fusion(dense, [])
        assert result[0]["metadata"] == {"key": "value"}

    def test_score_decreasing_order(self):
        """结果按分数降序排列"""
        dense = [
            {"id": f"id-{i}", "content": f"内容{i}"} for i in range(5)
        ]
        result = self.retriever._rrf_fusion(dense, [])
        scores = [r["score"] for r in result]
        assert scores == sorted(scores, reverse=True)

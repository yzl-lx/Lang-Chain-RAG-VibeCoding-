"""混合检索器 - Dense + Sparse + RRF 融合"""

import asyncio
from langchain_core.documents import Document as LCDocument
from langchain_core.retrievers import BaseRetriever
from pydantic import Field

from app.rag.embeddings import get_embeddings
from app.rag.vector_store import similarity_search, keyword_search


class HybridRetriever(BaseRetriever):
    """混合检索器：语义检索 + 关键词检索 + RRF 融合

    使用 Reciprocal Rank Fusion (RRF) 合并两路检索结果
    """

    top_k: int = Field(default=10)
    rrf_k: int = Field(default=60)

    def _get_relevant_documents(self, query: str) -> list[LCDocument]:
        """同步接口（LangChain 要求）"""
        return asyncio.run(self._aget_relevant_documents(query))

    async def _aget_relevant_documents(self, query: str) -> list[LCDocument]:
        """异步混合检索"""
        # 获取查询向量
        embeddings = get_embeddings()
        query_embedding = embeddings.embed_query(query)

        # 两路并行检索
        dense_results, sparse_results = await asyncio.gather(
            similarity_search(query_embedding, top_k=self.top_k),
            keyword_search(query, top_k=self.top_k),
            return_exceptions=True,
        )

        # 处理异常
        if isinstance(dense_results, Exception):
            dense_results = []
        if isinstance(sparse_results, Exception):
            sparse_results = []

        # RRF 融合
        fused = self._rrf_fusion(dense_results, sparse_results)

        # 转为 LangChain Document
        documents = []
        for item in fused[:self.top_k]:
            doc = LCDocument(
                page_content=item["content"],
                metadata={
                    "chunk_id": item["id"],
                    "document_id": item.get("document_id", ""),
                    "score": item["score"],
                    "chunk_index": item.get("chunk_index", 0),
                    **item.get("metadata", {}),
                },
            )
            documents.append(doc)

        return documents

    def _rrf_fusion(
        self,
        dense_results: list[dict],
        sparse_results: list[dict],
    ) -> list[dict]:
        """RRF (Reciprocal Rank Fusion) 融合

        RRF_score(d) = Σ 1/(k + rank_i(d))
        其中 k=60 是标准参数
        """
        scores = {}

        # 语义检索排名
        for rank, item in enumerate(dense_results):
            chunk_id = item["id"]
            scores[chunk_id] = scores.get(chunk_id, 0) + 1.0 / (self.rrf_k + rank + 1)

        # 关键词检索排名
        for rank, item in enumerate(sparse_results):
            chunk_id = item["id"]
            scores[chunk_id] = scores.get(chunk_id, 0) + 1.0 / (self.rrf_k + rank + 1)

        # 按 RRF 分数降序排列
        all_items = {item["id"]: item for item in dense_results + sparse_results}
        sorted_ids = sorted(scores, key=scores.get, reverse=True)

        result = []
        seen = set()
        for chunk_id in sorted_ids:
            if chunk_id not in seen and chunk_id in all_items:
                item = all_items[chunk_id]
                item["score"] = round(scores[chunk_id], 4)
                result.append(item)
                seen.add(chunk_id)

        return result

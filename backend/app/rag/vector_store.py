"""向量存储操作封装 - Python 余弦相似度计算

Windows 兼容方案：使用 PostgreSQL ARRAY 类型存储向量，
用 Python 计算余弦相似度（无需 pgvector C 扩展）。
"""

import math
import logging
from uuid import UUID

from sqlalchemy import text, select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_factory
from app.models.document import DocumentChunk

logger = logging.getLogger(__name__)


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """计算两个向量的余弦相似度 (0-1)"""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


async def add_chunks_to_store(
    document_id: UUID,
    chunks: list[dict],
    embeddings: list[list[float]],
) -> int:
    """将分块和向量写入数据库

    Args:
        document_id: 文档 ID
        chunks: 分块列表 [{"content": "...", "metadata": {...}, "chunk_index": 0}, ...]
        embeddings: 对应的向量列表

    Returns:
        int: 写入的分块数量
    """
    async with async_session_factory() as session:
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            chunk_record = DocumentChunk(
                document_id=document_id,
                content=chunk["content"],
                chunk_index=chunk.get("chunk_index", i),
                chunk_metadata=chunk.get("metadata", {}),
                embedding=embedding,
            )
            session.add(chunk_record)

        await session.commit()
        return len(chunks)


async def delete_chunks_by_document(document_id: UUID) -> int:
    """删除文档的所有分块"""
    async with async_session_factory() as session:
        result = await session.execute(
            select(DocumentChunk).where(DocumentChunk.document_id == document_id)
        )
        chunks = result.scalars().all()
        for chunk in chunks:
            await session.delete(chunk)
        await session.commit()
        return len(chunks)


async def similarity_search(
    query_embedding: list[float],
    top_k: int = 10,
) -> list[dict]:
    """向量相似度检索 (Python 计算余弦相似度)

    从数据库加载所有向量，在 Python 中计算相似度并排序。
    数据量在 10万 以下时性能可接受。
    """
    async with async_session_factory() as session:
        result = await session.execute(
            select(DocumentChunk).where(DocumentChunk.embedding.isnot(None))
        )
        chunks = result.scalars().all()

        # Python 计算余弦相似度
        scored = []
        for chunk in chunks:
            score = _cosine_similarity(query_embedding, chunk.embedding or [])
            scored.append((score, chunk))

        # 按分数降序排列
        scored.sort(key=lambda x: x[0], reverse=True)

        # 取 Top-K
        top_chunks = scored[:top_k]

        return [
            {
                "id": str(chunk.id),
                "content": chunk.content,
                "metadata": chunk.chunk_metadata or {},
                "document_id": str(chunk.document_id),
                "chunk_index": chunk.chunk_index,
                "score": round(score, 4),
            }
            for score, chunk in top_chunks
        ]


async def keyword_search(
    query: str,
    top_k: int = 10,
) -> list[dict]:
    """PostgreSQL 关键词全文检索

    使用参数化 ILIKE 查询（ORM 方式），防止 SQL 注入。
    先用 jieba 分词提取关键词，再通过 SQLAlchemy or_ 安全拼接条件。
    """
    import jieba

    words = list(jieba.cut(query))
    # 过滤掉单字词，构建参数化的 ILIKE 条件列表
    filtered_words = [w for w in words if len(w) > 1]

    if not filtered_words:
        return []

    async with async_session_factory() as session:
        # 安全方式：使用 SQLAlchemy ORM 的 ilike() 方法构建参数化查询
        # 每个关键词作为绑定参数传递，数据库驱动自动转义特殊字符
        conditions = [
            DocumentChunk.content.ilike(f"%{w}%")
            for w in filtered_words
        ]

        result = await session.execute(
            select(DocumentChunk)
            .where(or_(*conditions))
            .limit(top_k)
        )
        rows = result.scalars().all()

        return [
            {
                "id": str(row.id),
                "content": row.content,
                "metadata": row.chunk_metadata or {},
                "document_id": str(row.document_id),
                "chunk_index": row.chunk_index,
                "score": 0.5,  # 关键词匹配默认分数
            }
            for row in rows
        ]

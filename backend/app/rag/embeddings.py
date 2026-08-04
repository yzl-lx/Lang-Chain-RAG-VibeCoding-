"""百炼 Embedding 模型封装"""

from langchain_community.embeddings import DashScopeEmbeddings
from app.config import settings


def get_embeddings() -> DashScopeEmbeddings:
    """获取百炼 Embedding 模型实例"""
    return DashScopeEmbeddings(
        model=settings.embedding_model,
        dashscope_api_key=settings.dashscope_api_key,
    )

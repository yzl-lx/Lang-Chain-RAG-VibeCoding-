"""RAG Chain - 检索增强生成核心"""

from langchain_community.chat_models import ChatTongyi
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

from app.config import settings
from app.rag.retriever import HybridRetriever
from app.rag.citation import CitationExtractor
from app.rag.prompts import SYSTEM_PROMPT


def format_chat_history(history: list[tuple]) -> str:
    """格式化对话历史"""
    if not history:
        return "无历史对话"

    parts = []
    for i, (user_msg, assistant_msg) in enumerate(history[-5:], 1):
        if user_msg:
            parts.append(f"用户: {user_msg}")
        if assistant_msg:
            parts.append(f"助手: {assistant_msg}")
    return "\n".join(parts)


def format_docs(docs: list) -> str:
    """格式化检索文档为上下文"""
    return CitationExtractor.build_source_context(docs)


def get_rag_chain():
    """构建 RAG Chain

    Returns:
        Runnable: LangChain RAG Chain (支持 async stream)
    """
    # LLM
    llm = ChatTongyi(
        model=settings.llm_model,
        dashscope_api_key=settings.dashscope_api_key,
        temperature=settings.llm_temperature,
        streaming=True,
    )

    # 检索器
    retriever = HybridRetriever(top_k=settings.retrieval_top_k)

    # Prompt
    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human", "{question}"),
    ])

    # Chain: 检索 → 格式化 → 生成
    rag_chain = (
        {
            "context": lambda x: format_docs(
                retriever._get_relevant_documents(x["question"])
            ),
            "chat_history": lambda x: format_chat_history(x.get("chat_history", [])),
            "question": lambda x: x["question"],
        }
        | prompt
        | llm
        | StrOutputParser()
    )

    return rag_chain


# 创建全局单例
rag_chain = get_rag_chain()

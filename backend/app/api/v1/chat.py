"""聊天 & 问答 API 路由 - SSE 流式"""

import asyncio
import json
import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.chat_session import ChatSession
from app.models.chat_message import ChatMessage
from app.models.citation import Citation as CitationModel
from app.schemas.chat import (
    ChatRequest,
    CitationData,
    MessageResponse,
    MessageListResponse,
    FeedbackRequest,
)
from app.schemas.auth import MessageResponse as GenericMessageResponse
from app.rag.retriever import HybridRetriever
from app.rag.embeddings import get_embeddings
from app.rag.citation import CitationExtractor
from app.rag.prompts import SYSTEM_PROMPT
from app.config import settings
from langchain_community.chat_models import ChatTongyi
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

router = APIRouter(tags=["聊天问答"])

logger = logging.getLogger(__name__)


def _build_citations_from_docs(docs: list) -> list[dict]:
    """从检索到的文档列表构建引用数据

    将 LangChain Document 对象转换为前端可用的引用格式，
    包含文档名、分块文本、相关性分数等字段。
    """
    citations = []
    for i, doc in enumerate(docs):
        citations.append({
            "index": i + 1,
            "chunk_id": str(i),
            "document_name": doc.metadata.get("filename", "未知文档"),
            "chunk_text": doc.page_content[:300],
            "relevance_score": doc.metadata.get("score", 0.0),
        })
    return citations


async def _persist_chat_result(
    db: AsyncSession,
    session_id: UUID,
    session: ChatSession,
    full_answer: str,
    citations_data: list[dict],
    history_count: int,
) -> str:
    """保存助手消息和引用到数据库，更新会话标题

    将流式生成完成后的一次性数据库写入操作集中在此函数中，
    避免 event_generator 内联过多的持久化逻辑。
    """
    # 保存助手消息
    assistant_msg = ChatMessage(
        session_id=session_id,
        role="assistant",
        content=full_answer,
        token_count=len(full_answer),
    )
    db.add(assistant_msg)
    await db.flush()

    # 保存引用记录
    for cit in citations_data:
        try:
            citation_record = CitationModel(
                message_id=assistant_msg.id,
                document_id=None,
                chunk_index=cit["index"],
                chunk_text=cit["chunk_text"],
                relevance_score=cit["relevance_score"],
            )
            db.add(citation_record)
        except Exception as e:
            # 引用写入失败不应阻断整个问答流程，但必须记录日志以便排查
            logger.warning(
                "引用记录写入失败: chunk_index=%s, error=%s",
                cit.get("index"), e,
            )

    await db.flush()

    # 首轮对话后自动生成会话标题（取问题前50字）
    if history_count <= 2:
        session.title = full_answer[:50] + ("..." if len(full_answer) > 50 else "")
        await db.flush()

    return str(assistant_msg.id)


# ── Mock LLM 模块（仅用于压力测试）────────────────────────────────────────────
# 当 config.py 中 stress_test_mock_llm=True 时，
# 用此异步生成器替代真实的百炼 LLM 调用。
# 目的：节省 API 费用 + 避免百炼限流干扰压测结果。
# 模拟行为：每 50ms 产出一个假 token，共 ~150 个 token，约 7.5 秒完成。

_MOCK_ANSWER_TEXT = (
    "感谢您的提问！根据知识库中的相关信息[1]，iPhone 15 Pro Max "
    "配备了 4422mAh 大容量电池，支持 27W 有线快充和 15W MagSafe "
    "无线充电[2]。续航方面，视频播放最长可达 29 小时，流媒体视频播放 "
    "最长可达 25 小时[1]。此外，该机型采用了 A17 Pro 芯片，性能卓越，"
    "能够满足日常使用和重度游戏需求[3]。如果您想了解更多关于售后政策"
    "的信息，我们的产品支持 7 天无理由退货和 15 天内质量问题换货服务[4]。"
    "如有其他问题，欢迎继续咨询！"
)

# 将回答文本按中文自然粒度切分为 token 序列
# 每个 token 约 1~3 个字符，模拟 LLM 逐 token 输出的行为
_MOCK_TOKENS = [
    _MOCK_ANSWER_TEXT[i:i+2] if i % 3 == 0 else _MOCK_ANSWER_TEXT[i:i+1]
    for i in range(0, len(_MOCK_ANSWER_TEXT), 1)
]
# 过滤空 token
_MOCK_TOKENS = [t for t in _MOCK_TOKENS if t]
# 控制 token 总数，确保模拟时长合理
_MOCK_TOKENS = _MOCK_TOKENS[:150]


async def _mock_llm_stream():
    """模拟 LLM 流式输出的异步生成器

    每 50ms 产出一个 token，模拟 qwen-plus 的真实输出速度。
    这样检索、数据库读写、SSE 传输都是真实路径，
    只有 LLM 生成本身被替换为假数据。
    """
    for token in _MOCK_TOKENS:
        await asyncio.sleep(0.05)  # 模拟 LLM 生成延迟
        yield token


@router.get("/sessions/{session_id}/messages", response_model=MessageListResponse)
async def get_messages(
    session_id: UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """获取会话历史消息"""
    session = await db.get(ChatSession, session_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="会话不存在")

    count_result = await db.execute(
        select(func.count(ChatMessage.id)).where(ChatMessage.session_id == session_id)
    )
    total = count_result.scalar()

    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at)
        .offset(offset)
        .limit(limit)
    )
    messages = result.scalars().all()

    message_responses = []
    for msg in messages:
        citations_result = await db.execute(
            select(CitationModel).where(CitationModel.message_id == msg.id)
        )
        citations = citations_result.scalars().all()

        message_responses.append(
            MessageResponse(
                id=str(msg.id),
                session_id=str(msg.session_id),
                role=msg.role,
                content=msg.content,
                token_count=msg.token_count,
                feedback=msg.feedback,
                citations=[
                    CitationData(
                        chunk_id=str(c.id),
                        document_id=str(c.document_id),
                        document_name="",
                        chunk_text=c.chunk_text[:200],
                        chunk_index=c.chunk_index,
                        relevance_score=c.relevance_score,
                    )
                    for c in citations
                ],
                created_at=msg.created_at,
            )
        )

    return MessageListResponse(messages=message_responses, total=total)


@router.post("/sessions/{session_id}/chat")
async def chat_query(
    session_id: UUID,
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """SSE 流式问答接口"""
    session = await db.get(ChatSession, session_id)
    if not session or session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="会话不存在")

    # 保存用户消息
    user_msg = ChatMessage(
        session_id=session_id, role="user", content=request.question,
    )
    db.add(user_msg)
    await db.flush()

    # 获取对话历史
    history_result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(desc(ChatMessage.created_at))
        .limit(20)
    )
    history = list(history_result.scalars().all())[::-1]

    def format_history():
        parts = []
        for msg in history[:-1]:  # 排除刚保存的用户消息
            role = "用户" if msg.role == "user" else "助手"
            parts.append(f"{role}: {msg.content}")
            if len(parts) >= 10:
                break
        return "\n".join(parts) if parts else "无历史对话"

    # SSE 流式事件生成器 — 协调检索→引用→LLM生成→持久化全流程
    async def event_generator():
        full_answer = ""
        citations_data: list[dict] = []

        try:
            # Step 1: 混合检索（语义 + 关键词）
            retriever = HybridRetriever(top_k=settings.retrieval_top_k)
            docs = await retriever._aget_relevant_documents(request.question)

            # Step 2: 构建引用并发送 SSE citation 事件
            citations_data = _build_citations_from_docs(docs)
            for cit in citations_data:
                yield f"event: citation\ndata: {json.dumps(cit, ensure_ascii=False)}\n\n"

            # Step 3: 构建 RAG Prompt 和 LLM Chain
            context = CitationExtractor.build_source_context(docs)
            chat_history = format_history()

            llm = ChatTongyi(
                model=settings.llm_model,
                dashscope_api_key=settings.dashscope_api_key,
                temperature=settings.llm_temperature,
                streaming=True,
            )

            prompt = ChatPromptTemplate.from_messages([
                ("system", SYSTEM_PROMPT),
                ("human", "{question}"),
            ])

            # Step 4: LLM 流式生成 → SSE token 事件
            # 压力测试模式下使用 Mock LLM，避免花费 API 费用 + 绕过百炼限流
            if settings.stress_test_mock_llm:
                logger.info("🟡 Mock LLM 模式：使用模拟生成器替代百炼 API")
                stream = _mock_llm_stream()
            else:
                chain = prompt | llm | StrOutputParser()
                stream = chain.astream({
                    "context": context,
                    "chat_history": chat_history,
                    "question": request.question,
                })

            async for chunk in stream:
                if chunk:
                    full_answer += chunk
                    yield f"event: token\ndata: {json.dumps({'content': chunk}, ensure_ascii=False)}\n\n"

            # Step 5 & 6: 持久化消息 + 引用 + 更新会话标题
            message_id = await _persist_chat_result(
                db, session_id, session, full_answer, citations_data, len(history),
            )

            # Step 7: 发送完成事件
            yield f"event: done\ndata: {json.dumps({'message_id': message_id, 'total_tokens': len(full_answer)})}\n\n"

        except Exception as e:
            # 使用 logger.exception 记录完整堆栈到日志，而非 stdout
            # 客户端只返回通用错误提示，不泄露内部细节
            logger.exception("SSE 流式生成异常: %s", e)
            yield f"event: error\ndata: {json.dumps({'error': '生成回答时发生错误，请重试'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/messages/{message_id}/feedback", response_model=GenericMessageResponse)
async def submit_feedback(
    message_id: UUID,
    request: FeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """提交消息反馈"""
    message = await db.get(ChatMessage, message_id)
    if not message or message.role != "assistant":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="消息不存在")

    message.feedback = request.feedback
    await db.flush()
    return GenericMessageResponse(message="反馈已提交")

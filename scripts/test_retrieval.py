"""测试 RAG 检索"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
# 从环境变量读取 API Key（需先在 .env 或系统环境中设置 DASHSCOPE_API_KEY）
DASHSCOPE_API_KEY = os.environ.get("DASHSCOPE_API_KEY", "")
if not DASHSCOPE_API_KEY:
    print("❌ 请先设置环境变量 DASHSCOPE_API_KEY")
    sys.exit(1)

from app.rag.retriever import HybridRetriever


async def test():
    retriever = HybridRetriever(top_k=5)

    questions = [
        "iPhone 15 Pro Max 的电池容量是多少",
        "退货流程",
        "iPhone 15 颜色",
    ]

    for q in questions:
        print(f"\n问题: {q}")
        docs = await retriever._aget_relevant_documents(q)
        print(f"  找到 {len(docs)} 个相关文档:")
        for i, doc in enumerate(docs):
            score = doc.metadata.get("score", 0)
            text = doc.page_content[:100].replace("\n", " ")
            print(f"  [{i+1}] score={score:.4f} | {text}..." if len(doc.page_content) > 100 else f"  [{i+1}] score={score:.4f} | {text}")


if __name__ == "__main__":
    asyncio.run(test())

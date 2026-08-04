"""FastAPI 应用入口"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api.v1 import auth, sessions, chat, admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    print(f"🚀 {settings.app_name} 启动中...")
    print(f"   数据库: {settings.database_url[:50]}...")
    print(f"   百炼模型: {settings.llm_model}")
    print(f"   Embedding: {settings.embedding_model}")
    yield
    # 关闭时
    print("👋 应用关闭")


app = FastAPI(
    title=settings.app_name,
    description="基于 LangChain 的企业级 RAG 知识库问答系统（电商场景）",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth.router, prefix="/api/v1")
app.include_router(sessions.router, prefix="/api/v1")
app.include_router(chat.router, prefix="/api/v1")  # Chat 路由（含 SSE）
app.include_router(admin.router, prefix="/api/v1")  # 管理后台路由


@app.get("/health")
async def health_check():
    """健康检查端点"""
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": "1.0.0",
    }

"""数据库连接管理 - 异步 SQLAlchemy"""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.config import settings

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    pool_size=20,        # 常驻连接数（原5→20，支持更多并发用户）
    max_overflow=30,     # 突发额外连接（原5→30，峰值可达50连接）
    pool_timeout=10,     # 等待连接的超时秒数（默认30s太长，10s快速失败）
    pool_pre_ping=True,  # 使用前检查连接是否存活
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """SQLAlchemy 声明式基类"""
    pass


async def get_db():
    """FastAPI 依赖注入 - 获取数据库会话"""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise

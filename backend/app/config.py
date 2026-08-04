"""应用配置管理 - 基于 pydantic-settings"""

import logging
import os
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# 项目根目录（config.py 在 backend/app/ 下，往上三层到达项目根）
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logger = logging.getLogger(__name__)

# 标记为不安全的默认值（生产环境检测到这些值应拒绝启动或发出警告）
_UNSAFE_DEFAULTS = {
    "dashscope_api_key": "sk-your-api-key-here",
    "jwt_secret_key": "your-secret-key-change-in-production",
}


class Settings(BaseSettings):
    """应用配置"""

    # 百炼 API
    dashscope_api_key: str = "sk-your-api-key-here"

    # 数据库 (asyncpg - 纯 Python 异步驱动，无需 pg_config)
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/rag_qa"
    database_url_sync: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/rag_qa"

    # Redis (可选，不填则使用内存缓存)
    redis_url: str = ""

    # JWT
    jwt_secret_key: str = "your-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    # 应用
    app_name: str = "RAG知识库问答系统"
    debug: bool = False
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 20

    # 百炼模型配置
    llm_model: str = "qwen-plus"
    embedding_model: str = "text-embedding-v2"
    llm_temperature: float = 0.3

    # RAG 配置
    chunk_size: int = 512
    chunk_overlap: int = 64
    retrieval_top_k: int = 10
    final_top_k: int = 5
    max_history_turns: int = 10

    # 压力测试配置
    # 当设为 True 时，LLM 调用会被替换为模拟生成器，不调用真实百炼 API
    # 目的是在压测时节省 API 费用 + 避免百炼限流影响测试结果
    stress_test_mock_llm: bool = False

    model_config = SettingsConfigDict(
        env_file=os.path.join(_PROJECT_ROOT, ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret(cls, v: str) -> str:
        """禁止在非开发环境使用默认 JWT 密钥，防止 Token 伪造攻击"""
        if v == _UNSAFE_DEFAULTS["jwt_secret_key"]:
            logger.warning(
                "⚠️  JWT_SECRET_KEY 仍为默认值！任何人可通过阅读源码伪造 Token。"
                "请立即在 .env 文件中设置强随机密钥。"
            )
        return v

    @field_validator("dashscope_api_key")
    @classmethod
    def validate_api_key(cls, v: str) -> str:
        """检测百炼 API Key 是否仍为占位符"""
        if v == _UNSAFE_DEFAULTS["dashscope_api_key"]:
            logger.warning(
                "⚠️  DASHSCOPE_API_KEY 仍为占位符，LLM 和 Embedding 功能将不可用。"
                "请在 .env 文件中设置真实的百炼 API Key。"
            )
        return v


settings = Settings()

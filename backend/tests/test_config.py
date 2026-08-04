"""测试应用配置管理"""

import pytest
from unittest.mock import patch


class TestSettings:
    """应用配置类测试"""

    def test_settings_default_values(self):
        """测试默认配置值"""
        with patch.dict("os.environ", {}, clear=True):
            # 由于 pydantic-settings 会读取环境变量，我们直接验证默认值
            from app.config import settings

            assert settings.app_name == "RAG知识库问答系统"
            assert settings.llm_model == "qwen-plus"
            assert settings.embedding_model == "text-embedding-v2"
            assert settings.llm_temperature == 0.3
            assert settings.chunk_size == 512
            assert settings.chunk_overlap == 64
            assert settings.retrieval_top_k == 10
            assert settings.final_top_k == 5
            assert settings.max_history_turns == 10
            assert settings.access_token_expire_minutes == 15
            assert settings.refresh_token_expire_days == 7
            assert settings.jwt_algorithm == "HS256"
            assert settings.max_upload_size_mb == 20

    def test_settings_debug_default_true(self):
        """测试 debug 模式默认为 True"""
        from app.config import settings
        assert settings.debug is True

    def test_settings_upload_dir_default(self):
        """测试默认上传目录"""
        from app.config import settings
        assert settings.upload_dir == "./uploads"

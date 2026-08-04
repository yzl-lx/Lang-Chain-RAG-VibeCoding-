"""测试安全工具模块 — JWT Token + 密码哈希"""

import pytest
import hashlib
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta, timezone

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    hash_token,
    decode_access_token,
)
from jose import JWTError


class TestPasswordHashing:

    def test_hash_password_returns_string(self):
        """hash_password 返回字符串"""
        result = hash_password("test_password")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_hash_password_produces_different_results(self):
        """相同密码每次生成不同的哈希值（salt 随机）"""
        h1 = hash_password("same_password")
        h2 = hash_password("same_password")
        assert h1 != h2

    def test_verify_password_correct(self):
        """正确密码验证通过"""
        hashed = hash_password("correct_password")
        assert verify_password("correct_password", hashed) is True

    def test_verify_password_incorrect(self):
        """错误密码验证失败"""
        hashed = hash_password("correct_password")
        assert verify_password("wrong_password", hashed) is False

    def test_verify_password_with_empty_password(self):
        """空密码验证"""
        hashed = hash_password("")
        assert verify_password("", hashed) is True
        assert verify_password("not_empty", hashed) is False


class TestTokenCreation:

    def test_create_access_token_returns_string(self):
        """create_access_token 返回 JWT 字符串"""
        with patch("app.core.security.settings") as mock_settings:
            mock_settings.jwt_secret_key = "test-secret"
            mock_settings.jwt_algorithm = "HS256"
            mock_settings.access_token_expire_minutes = 15

            token = create_access_token("user-uuid", "user")
            assert isinstance(token, str)
            assert token.count(".") == 2  # JWT has 3 parts

    def test_create_refresh_token_returns_string(self):
        """create_refresh_token 返回随机字符串"""
        token = create_refresh_token()
        assert isinstance(token, str)
        assert len(token) > 0

    def test_create_refresh_token_produces_unique_values(self):
        """每次生成不同的 Refresh Token"""
        t1 = create_refresh_token()
        t2 = create_refresh_token()
        assert t1 != t2

    def test_hash_token_returns_sha256_hex(self):
        """hash_token 返回 SHA256 十六进制字符串"""
        result = hash_token("my_refresh_token")
        assert isinstance(result, str)
        assert len(result) == 64  # SHA256 = 64 hex chars
        # 验证确实是 SHA256
        assert result == hashlib.sha256("my_refresh_token".encode()).hexdigest()


class TestDecodeAccessToken:

    def test_decode_valid_token(self):
        """解码有效的 JWT Token"""
        with patch("app.core.security.settings") as mock_settings:
            mock_settings.jwt_secret_key = "test-secret"
            mock_settings.jwt_algorithm = "HS256"
            mock_settings.access_token_expire_minutes = 15

            token = create_access_token("user-uuid", "user")
            payload = decode_access_token(token)

            assert payload["sub"] == "user-uuid"
            assert payload["role"] == "user"
            assert payload["type"] == "access"

    def test_decode_invalid_token_raises_jwt_error(self):
        """解码无效 Token 抛出 JWTError"""
        with patch("app.core.security.settings") as mock_settings:
            mock_settings.jwt_secret_key = "test-secret"
            mock_settings.jwt_algorithm = "HS256"

            with pytest.raises(JWTError):
                decode_access_token("invalid.token.here")

    def test_decode_token_wrong_type(self):
        """解码非 access 类型的 Token"""
        from jose import jwt

        with patch("app.core.security.settings") as mock_settings:
            mock_settings.jwt_secret_key = "test-secret"
            mock_settings.jwt_algorithm = "HS256"

            # 创建一个 type 不是 "access" 的 token
            payload = {
                "sub": "user-uuid",
                "type": "refresh",
                "exp": datetime.now(timezone.utc) + timedelta(minutes=15),
            }
            wrong_type_token = jwt.encode(
                payload,
                mock_settings.jwt_secret_key,
                algorithm=mock_settings.jwt_algorithm,
            )

            with pytest.raises(JWTError):
                decode_access_token(wrong_type_token)

    def test_decode_expired_token(self):
        """解码过期的 Token"""
        from jose import jwt

        with patch("app.core.security.settings") as mock_settings:
            mock_settings.jwt_secret_key = "test-secret"
            mock_settings.jwt_algorithm = "HS256"

            # 创建已过期的 token
            payload = {
                "sub": "user-uuid",
                "type": "access",
                "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
            }
            expired_token = jwt.encode(
                payload,
                mock_settings.jwt_secret_key,
                algorithm=mock_settings.jwt_algorithm,
            )

            with pytest.raises(JWTError):
                decode_access_token(expired_token)

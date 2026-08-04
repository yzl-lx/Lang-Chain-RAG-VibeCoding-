"""测试认证相关 Pydantic 模型的校验逻辑"""

import pytest
from pydantic import ValidationError

from app.schemas.auth import (
    UserRegisterRequest,
    UserLoginRequest,
    ChangePasswordRequest,
    TokenResponse,
    UserInfo,
    MessageResponse,
)


class TestUserRegisterRequest:

    def test_valid_registration_data(self):
        """有效的注册数据通过校验"""
        req = UserRegisterRequest(username="valid_user", password="secure123")
        assert req.username == "valid_user"
        assert req.password == "secure123"

    def test_username_too_short(self):
        """用户名过短（少于3字符）抛出 ValidationError"""
        with pytest.raises(ValidationError):
            UserRegisterRequest(username="ab", password="secure123")

    def test_username_too_long(self):
        """用户名过长（超过50字符）抛出 ValidationError"""
        too_long_username = "a" * 51
        with pytest.raises(ValidationError):
            UserRegisterRequest(username=too_long_username, password="secure123")

    def test_password_too_short(self):
        """密码过短（少于6字符）抛出 ValidationError"""
        with pytest.raises(ValidationError):
            UserRegisterRequest(username="valid_user", password="12345")

    def test_password_too_long(self):
        """密码过长（超过100字符）抛出 ValidationError"""
        too_long_password = "a" * 101
        with pytest.raises(ValidationError):
            UserRegisterRequest(username="valid_user", password=too_long_password)

    def test_missing_username(self):
        """缺少 username 字段抛出 ValidationError"""
        with pytest.raises(ValidationError):
            UserRegisterRequest(password="secure123")

    def test_missing_password(self):
        """缺少 password 字段抛出 ValidationError"""
        with pytest.raises(ValidationError):
            UserRegisterRequest(username="valid_user")


class TestUserLoginRequest:

    def test_valid_login_data(self):
        """有效的登录数据通过校验"""
        req = UserLoginRequest(username="user", password="pass123")
        assert req.username == "user"
        assert req.password == "pass123"


class TestChangePasswordRequest:

    def test_valid_change_password(self):
        """有效的修改密码请求通过校验"""
        req = ChangePasswordRequest(old_password="old123", new_password="new456")
        assert req.old_password == "old123"
        assert req.new_password == "new456"

    def test_new_password_too_short(self):
        """新密码过短抛出 ValidationError"""
        with pytest.raises(ValidationError):
            ChangePasswordRequest(old_password="old123", new_password="12345")


class TestTokenResponse:

    def test_create_token_response(self):
        """创建 TokenResponse"""
        user = UserInfo(id="uuid-123", username="test", role="user", is_active=True)
        resp = TokenResponse(access_token="token_abc", user=user)
        assert resp.access_token == "token_abc"
        assert resp.token_type == "bearer"
        assert resp.user.username == "test"


class TestUserInfo:

    def test_create_active_user_info(self):
        """创建活跃用户信息"""
        user = UserInfo(id="uuid-123", username="test", role="user", is_active=True)
        assert user.id == "uuid-123"
        assert user.username == "test"
        assert user.role == "user"
        assert user.is_active is True

    def test_create_inactive_user_info(self):
        """创建被禁用的用户信息"""
        user = UserInfo(id="uuid-456", username="banned", role="user", is_active=False)
        assert user.is_active is False


class TestMessageResponse:

    def test_create_message_response(self):
        """创建通用消息响应"""
        resp = MessageResponse(message="操作成功")
        assert resp.message == "操作成功"

    def test_message_response_empty_string(self):
        """空字符串消息"""
        resp = MessageResponse(message="")
        assert resp.message == ""

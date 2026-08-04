"""测试健康检查和 dependencies 鉴权函数"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from uuid import uuid4

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from jose import JWTError, jwt


class TestHealthEndpoint:

    @pytest.mark.anyio
    async def test_health_returns_ok(self):
        """健康检查返回 ok 状态"""
        from httpx import AsyncClient, ASGITransport
        from app.main import app

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/health")
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "ok"
            assert "app" in data
            assert "version" in data


class TestDependenciesGetCurrentUser:

    @pytest.mark.anyio
    async def test_no_credentials_raises_401(self, mock_db_session):
        """无 Token 时返回 401"""
        from app.dependencies import get_current_user

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(credentials=None, db=mock_db_session)

        assert exc_info.value.status_code == 401
        assert "请先登录" in exc_info.value.detail

    @pytest.mark.anyio
    async def test_invalid_token_raises_401(self, mock_db_session):
        """无效 Token 返回 401"""
        from app.dependencies import get_current_user

        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid.token")

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(credentials=credentials, db=mock_db_session)

        assert exc_info.value.status_code == 401

    @pytest.mark.anyio
    async def test_user_not_found_raises_401(self, mock_db_session):
        """Token 有效但用户不存在返回 401"""
        from app.dependencies import get_current_user
        import uuid
        test_uuid = str(uuid.uuid4())

        with patch("app.dependencies.decode_access_token") as mock_decode:
            mock_decode.return_value = {"sub": test_uuid, "role": "user", "type": "access"}

            mock_db_session.get = AsyncMock(return_value=None)
            credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="valid.token")

            with pytest.raises(HTTPException) as exc_info:
                await get_current_user(credentials=credentials, db=mock_db_session)

            assert exc_info.value.status_code == 401
            assert "用户不存在" in exc_info.value.detail

    @pytest.mark.anyio
    async def test_inactive_user_raises_401(self, mock_db_session):
        """Token 有效但用户已禁用返回 401"""
        from app.dependencies import get_current_user
        import uuid
        test_uuid = str(uuid.uuid4())

        with patch("app.dependencies.decode_access_token") as mock_decode:
            mock_decode.return_value = {"sub": test_uuid, "role": "user", "type": "access"}

            inactive_user = MagicMock()
            inactive_user.is_active = False
            mock_db_session.get = AsyncMock(return_value=inactive_user)
            credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="valid.token")

            with pytest.raises(HTTPException) as exc_info:
                await get_current_user(credentials=credentials, db=mock_db_session)

            assert exc_info.value.status_code == 401
            assert "被禁用" in exc_info.value.detail

    @pytest.mark.anyio
    async def test_valid_token_returns_user(self, mock_db_session, mock_user):
        """有效 Token 返回用户对象"""
        from app.dependencies import get_current_user
        import uuid

        with patch("app.dependencies.decode_access_token") as mock_decode:
            mock_decode.return_value = {"sub": str(mock_user.id), "role": "user", "type": "access"}
            mock_db_session.get = AsyncMock(return_value=mock_user)
            credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="valid.token")

            result = await get_current_user(credentials=credentials, db=mock_db_session)

            assert result == mock_user
            mock_db_session.get.assert_called_once()


class TestDependenciesGetCurrentAdmin:

    @pytest.mark.anyio
    async def test_user_role_returns_user(self, mock_user):
        """非 admin 用户返回 403"""
        from app.dependencies import get_current_admin

        mock_user.role = "user"

        with pytest.raises(HTTPException) as exc_info:
            await get_current_admin(current_user=mock_user)

        assert exc_info.value.status_code == 403
        assert "仅管理员" in exc_info.value.detail

    @pytest.mark.anyio
    async def test_admin_role_returns_user(self, mock_admin_user):
        """admin 用户通过校验"""
        from app.dependencies import get_current_admin

        mock_admin_user.role = "admin"
        result = await get_current_admin(current_user=mock_admin_user)

        assert result == mock_admin_user


class TestDependenciesGetOptionalUser:

    @pytest.mark.anyio
    async def test_no_credentials_returns_none(self, mock_db_session):
        """无 Token 直接返回 None（不抛异常）"""
        from app.dependencies import get_optional_user

        result = await get_optional_user(credentials=None, db=mock_db_session)
        assert result is None

    @pytest.mark.anyio
    async def test_invalid_token_returns_none(self, mock_db_session):
        """无效 Token 返回 None"""
        from app.dependencies import get_optional_user

        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid.token")
        result = await get_optional_user(credentials=credentials, db=mock_db_session)
        assert result is None

    @pytest.mark.anyio
    async def test_valid_token_returns_user(self, mock_db_session, mock_user):
        """有效 Token 返回用户"""
        from app.dependencies import get_optional_user
        import uuid

        with patch("app.dependencies.decode_access_token") as mock_decode:
            mock_decode.return_value = {"sub": str(mock_user.id), "role": "user", "type": "access"}
            mock_db_session.get = AsyncMock(return_value=mock_user)
            credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="valid.token")

            result = await get_optional_user(credentials=credentials, db=mock_db_session)

            assert result == mock_user

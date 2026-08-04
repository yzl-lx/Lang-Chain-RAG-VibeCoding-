"""pytest 全局配置和 fixtures"""

import pytest
from unittest.mock import AsyncMock, MagicMock


@pytest.fixture
def mock_db_session():
    """Mock 数据库会话"""
    session = AsyncMock()
    session.execute = AsyncMock()
    session.get = AsyncMock()
    session.add = MagicMock()
    session.flush = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.delete = AsyncMock()
    return session


@pytest.fixture
def mock_user():
    """创建 Mock 用户对象"""
    import uuid
    user = MagicMock()
    user.id = uuid.uuid4()
    user.username = "testuser"
    user.password_hash = "hashed_password"
    user.role = "user"
    user.is_active = True
    return user


@pytest.fixture
def mock_admin_user():
    """创建 Mock 管理员用户对象"""
    import uuid
    admin = MagicMock()
    admin.id = uuid.uuid4()
    admin.username = "admin"
    admin.password_hash = "hashed_password"
    admin.role = "admin"
    admin.is_active = True
    return admin

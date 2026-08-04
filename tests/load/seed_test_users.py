"""批量创建压力测试用户

为 Locust 压力测试准备测试账号池。
创建 20 个普通用户，使用统一密码，方便压测脚本循环使用。

运行方式（在项目根目录）:
    python tests/load/seed_test_users.py

或从 backend 目录:
    python ../tests/load/seed_test_users.py
"""

import sys
import os
import asyncio

# 添加 backend 到 Python 路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))

from app.core.database import async_session_factory
from app.models.user import User
from app.core.security import hash_password
from sqlalchemy import select

# 测试用户配置
TEST_USER_COUNT = 20
TEST_USER_PREFIX = "testuser"
TEST_USER_PASSWORD = "test1234"


async def seed_test_users():
    """批量创建压力测试用户"""
    created = 0
    skipped = 0

    async with async_session_factory() as session:
        for i in range(1, TEST_USER_COUNT + 1):
            username = f"{TEST_USER_PREFIX}{i}"

            # 检查用户是否已存在，避免重复创建
            result = await session.execute(
                select(User).where(User.username == username)
            )
            existing = result.scalar_one_or_none()

            if existing:
                skipped += 1
                continue

            # 创建普通用户
            user = User(
                username=username,
                password_hash=hash_password(TEST_USER_PASSWORD),
                role="user",
                is_active=True,
            )
            session.add(user)
            created += 1

        await session.commit()

    # 输出创建结果
    print(f"✅ 测试用户创建完成!")
    print(f"   新建: {created} 个")
    print(f"   已存在(跳过): {skipped} 个")
    print(f"   总计: {TEST_USER_COUNT} 个")
    print(f"   用户名格式: {TEST_USER_PREFIX}1 ~ {TEST_USER_PREFIX}{TEST_USER_COUNT}")
    print(f"   密码: {TEST_USER_PASSWORD}")
    print("")
    print("💡 提示: 这些用户仅用于压力测试，请勿在生产环境使用。")


if __name__ == "__main__":
    asyncio.run(seed_test_users())

"""管理员种子数据脚本

创建默认管理员账户: admin / 123456
运行方式: python scripts/seed_admin.py
"""

import sys
import os
import asyncio

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.core.database import async_session_factory
from app.models.user import User
from app.core.security import hash_password
from sqlalchemy import select


async def seed_admin():
    """创建默认管理员"""
    async with async_session_factory() as session:
        # 检查是否已存在
        result = await session.execute(
            select(User).where(User.username == "admin")
        )
        existing = result.scalar_one_or_none()

        if existing:
            print("⚠️  管理员账户已存在，跳过创建")
            print(f"   用户名: {existing.username}")
            print(f"   角色: {existing.role}")
            return

        # 创建管理员
        admin = User(
            username="admin",
            password_hash=hash_password("123456"),
            role="admin",
            is_active=True,
        )
        session.add(admin)
        await session.commit()

        print("✅ 管理员账户创建成功!")
        print(f"   用户名: admin")
        print(f"   密码: 123456")
        print(f"   角色: admin")
        print("")
        print("⚠️  请在首次登录后修改默认密码!")


if __name__ == "__main__":
    asyncio.run(seed_admin())

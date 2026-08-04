"""测试 FastAPI 健康检查端点"""

import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.mark.anyio
async def test_health_check_status_code():
    """健康检查返回 200"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200


@pytest.mark.anyio
async def test_health_check_body():
    """健康检查返回正确的 JSON 结构"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")
        data = response.json()
        assert "status" in data
        assert data["status"] == "ok"
        assert "app" in data
        assert "version" in data

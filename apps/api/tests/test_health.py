"""Tests for FastAPI health, readiness, middleware, and v1 info endpoints."""

import pytest
from httpx import ASGITransport, AsyncClient

from mediflow.platform.config import Settings
from mediflow_api.main import create_app


@pytest.mark.asyncio
async def test_health_endpoint_returns_ok_and_request_id() -> None:
    app = create_app(Settings(log_json=False))
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health", headers={"X-Request-ID": "req-123"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "req-123"
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "api"


@pytest.mark.asyncio
async def test_v1_info_endpoint() -> None:
    app = create_app(Settings(log_json=False))
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/info")

    assert response.status_code == 200
    body = response.json()
    assert body["api_version"] == "v1"
    assert body["name"] == "MediFlow AI"

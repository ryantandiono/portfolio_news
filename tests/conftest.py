"""Shared pytest fixtures for API integration tests."""

import pytest

from portfolio_api.database import engine, init_db


@pytest.fixture(scope="session", autouse=True)
async def _ensure_db_schema():
    await init_db()
    yield
    await engine.dispose()


@pytest.fixture
async def api_client():
    from httpx import ASGITransport, AsyncClient

    from portfolio_api.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("PERSONAL_MODE", "false")
os.environ.setdefault("AUTH_DISABLED", "false")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://portfolio:portfolio@localhost:5432/portfolio_analyzer",
)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages"))
sys.path.insert(0, str(ROOT / "apps" / "api"))

from sqlalchemy import select

from portfolio_api.auth import get_current_user
from portfolio_api.config import settings
from portfolio_api.database import async_session
from portfolio_api.main import app
from portfolio_api.models import SubscriptionTier, User


@pytest.fixture
async def free_user():
    async with async_session() as db:
        result = await db.execute(select(User).where(User.clerk_id == "test-free-user"))
        user = result.scalar_one_or_none()
        if not user:
            user = User(
                clerk_id="test-free-user",
                email="free@test.local",
                tier=SubscriptionTier.free,
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
        elif user.tier != SubscriptionTier.free:
            user.tier = SubscriptionTier.free
            await db.commit()
            await db.refresh(user)
        yield user


@pytest.mark.asyncio
@pytest.mark.skipif(settings.personal_mode, reason="Entitlements bypassed in personal mode")
async def test_monte_carlo_blocked_for_free_tier(free_user):
    from httpx import ASGITransport, AsyncClient

    async def override_user():
        return free_user

    app.dependency_overrides[get_current_user] = override_user
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            r = await client.post(
                "/analyze",
                json={
                    "holdings": [{"ticker": "URA", "quantity": 1, "currency": "USD"}],
                    "monte_carlo": True,
                },
            )
            assert r.status_code == 403
    finally:
        app.dependency_overrides.clear()

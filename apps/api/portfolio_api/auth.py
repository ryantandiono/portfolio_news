"""Personal-mode auth: single local user for API and bot workflows."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from portfolio_api.database import get_db
from portfolio_api.models import Portfolio, SubscriptionTier, User

PERSONAL_USER_ID = "dev-user"
PERSONAL_USER_EMAIL = "dev@localhost"


async def get_current_user(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    result = await db.execute(select(User).where(User.clerk_id == PERSONAL_USER_ID))
    user = result.scalar_one_or_none()
    if not user:
        user = User(
            clerk_id=PERSONAL_USER_ID,
            email=PERSONAL_USER_EMAIL,
            tier=SubscriptionTier.pro,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
    return user


async def verify_portfolio_owner(
    portfolio_id: uuid.UUID,
    user: User,
    db: AsyncSession,
) -> Portfolio:
    result = await db.execute(
        select(Portfolio).where(Portfolio.id == portfolio_id, Portfolio.user_id == user.id)
    )
    portfolio = result.scalar_one_or_none()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return portfolio

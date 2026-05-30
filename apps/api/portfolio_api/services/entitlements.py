from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from portfolio_api.config import settings
from portfolio_api.models import SubscriptionTier, UsageCounter, User


def current_year_month() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


async def check_and_increment_usage(db: AsyncSession, user: User) -> None:
    if settings.personal_mode or settings.auth_disabled:
        return
    if user.tier == SubscriptionTier.pro:
        return

    ym = current_year_month()
    result = await db.execute(
        select(UsageCounter).where(
            UsageCounter.user_id == user.id,
            UsageCounter.year_month == ym,
        )
    )
    counter = result.scalar_one_or_none()
    if counter is None:
        counter = UsageCounter(user_id=user.id, year_month=ym, run_count=0)
        db.add(counter)

    if counter.run_count >= settings.free_tier_monthly_runs:
        raise HTTPException(
            status_code=402,
            detail=f"Free tier limit ({settings.free_tier_monthly_runs} runs/month) reached. Upgrade to Pro.",
        )

    counter.run_count += 1
    await db.commit()


def require_monte_carlo_access(user: User) -> None:
    if settings.personal_mode or settings.auth_disabled:
        return
    if user.tier != SubscriptionTier.pro:
        raise HTTPException(status_code=403, detail="Monte Carlo requires Pro subscription")

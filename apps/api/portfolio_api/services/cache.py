"""Postgres-backed price cache (Phase 5)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from portfolio_api.models import PriceCache


async def get_cached_prices(
    db: AsyncSession, ticker: str, period: str, max_age_minutes: int = 15
) -> dict | None:
    result = await db.execute(
        select(PriceCache)
        .where(PriceCache.ticker == ticker, PriceCache.period == period)
        .order_by(PriceCache.fetched_at.desc())
        .limit(1)
    )
    row = result.scalar_one_or_none()
    if not row:
        return None
    age = datetime.now(timezone.utc) - row.fetched_at.replace(tzinfo=timezone.utc)
    if age > timedelta(minutes=max_age_minutes):
        return None
    return row.payload


async def set_cached_prices(db: AsyncSession, ticker: str, period: str, payload: dict) -> None:
    db.add(PriceCache(ticker=ticker, period=period, payload=payload))
    await db.commit()

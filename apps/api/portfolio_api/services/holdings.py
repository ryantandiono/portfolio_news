"""Shared live holdings helpers for personal portfolio workflows."""

from __future__ import annotations

import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from portfolio_api.models import Holding, Portfolio, SubscriptionTier, User
from quant_engine.data.symbols import normalize_market_ticker
from quant_engine.models import Holding as QuantHolding

PERSONAL_USER_ID = "dev-user"
PERSONAL_USER_EMAIL = "dev@localhost"
DEFAULT_PORTFOLIO_NAME = "My Portfolio"


def normalize_ticker(ticker: str) -> str:
    return normalize_market_ticker(ticker)


def normalize_currency(currency: str | None) -> str:
    return (currency or "USD").strip().upper()


async def get_live_holdings(db: AsyncSession, portfolio_id: uuid.UUID) -> list[Holding]:
    result = await db.execute(
        select(Holding).where(Holding.portfolio_id == portfolio_id).order_by(Holding.ticker)
    )
    return list(result.scalars().all())


async def get_or_create_personal_portfolio(db: AsyncSession) -> Portfolio:
    result = await db.execute(select(User).where(User.clerk_id == PERSONAL_USER_ID).limit(1))
    user = result.scalar_one_or_none()
    if not user:
        user = User(
            clerk_id=PERSONAL_USER_ID,
            email=PERSONAL_USER_EMAIL,
            tier=SubscriptionTier.pro,
        )
        db.add(user)
        await db.flush()

    portfolio_result = await db.execute(
        select(Portfolio)
        .where(Portfolio.user_id == user.id)
        .options(selectinload(Portfolio.holdings))
        .limit(1)
    )
    portfolio = portfolio_result.scalar_one_or_none()
    if portfolio:
        return portfolio

    portfolio = Portfolio(user_id=user.id, name=DEFAULT_PORTFOLIO_NAME)
    db.add(portfolio)
    await db.flush()
    await db.refresh(portfolio, ["holdings"])
    return portfolio


async def replace_holdings(
    db: AsyncSession,
    portfolio_id: uuid.UUID,
    holdings: list[QuantHolding],
) -> None:
    await db.execute(delete(Holding).where(Holding.portfolio_id == portfolio_id))
    for holding in holdings:
        if holding.quantity <= 0:
            continue
        db.add(
            Holding(
                portfolio_id=portfolio_id,
                ticker=normalize_ticker(holding.ticker),
                quantity=holding.quantity,
                currency=normalize_currency(holding.currency),
                display_name=holding.name,
                asset_type=holding.type,
            )
        )


async def apply_buy(
    db: AsyncSession,
    portfolio_id: uuid.UUID,
    ticker: str,
    quantity: float,
    currency: str = "USD",
) -> Holding:
    if quantity <= 0:
        raise ValueError("Buy quantity must be greater than 0")

    normalized_ticker = normalize_ticker(ticker)
    result = await db.execute(
        select(Holding).where(
            Holding.portfolio_id == portfolio_id,
            Holding.ticker == normalized_ticker,
        )
    )
    holding = result.scalar_one_or_none()
    if holding:
        holding.quantity += quantity
        holding.currency = normalize_currency(currency or holding.currency)
        return holding

    holding = Holding(
        portfolio_id=portfolio_id,
        ticker=normalized_ticker,
        quantity=quantity,
        currency=normalize_currency(currency),
    )
    db.add(holding)
    await db.flush()
    return holding


async def apply_sell(
    db: AsyncSession,
    portfolio_id: uuid.UUID,
    ticker: str,
    quantity: float,
) -> Holding | None:
    if quantity <= 0:
        raise ValueError("Sell quantity must be greater than 0")

    normalized_ticker = normalize_ticker(ticker)
    result = await db.execute(
        select(Holding).where(
            Holding.portfolio_id == portfolio_id,
            Holding.ticker == normalized_ticker,
        )
    )
    holding = result.scalar_one_or_none()
    if not holding:
        raise ValueError(f"{normalized_ticker} is not in your portfolio")

    holding.quantity -= quantity
    if holding.quantity <= 0:
        await db.delete(holding)
        return None
    return holding


def holdings_to_quant(holdings: list[Holding]) -> list[QuantHolding]:
    return [
        QuantHolding(
            ticker=holding.ticker,
            quantity=holding.quantity,
            currency=holding.currency,
            name=holding.display_name,
            type=holding.asset_type,
        )
        for holding in holdings
    ]

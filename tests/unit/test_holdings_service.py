import uuid

import pytest
from sqlalchemy import select

from portfolio_api.database import async_session
from portfolio_api.models import Holding, Portfolio, SubscriptionTier, User
from portfolio_api.services.holdings import (
    apply_buy,
    apply_sell,
    holdings_to_quant,
    normalize_ticker,
    replace_holdings,
)
from quant_engine.models import Holding as QuantHolding


def test_normalize_ticker_converts_common_crypto_to_yahoo_pair():
    assert normalize_ticker("btc") == "BTC-USD"
    assert normalize_ticker("BTC/USD") == "BTC-USD"


async def _create_portfolio():
    async with async_session() as db:
        user = User(
            clerk_id=f"test-user-{uuid.uuid4()}",
            email="test@example.com",
            tier=SubscriptionTier.pro,
        )
        db.add(user)
        await db.flush()
        portfolio = Portfolio(user_id=user.id, name="Test Portfolio")
        db.add(portfolio)
        await db.commit()
        return portfolio.id


@pytest.mark.asyncio
async def test_apply_buy_adds_and_increments_holding():
    portfolio_id = await _create_portfolio()

    async with async_session() as db:
        holding = await apply_buy(db, portfolio_id, "aapl", 2, "usd")
        assert holding.ticker == "AAPL"
        assert holding.quantity == 2
        assert holding.currency == "USD"

        holding = await apply_buy(db, portfolio_id, "AAPL", 3, "USD")
        await db.commit()

    assert holding.quantity == 5


@pytest.mark.asyncio
async def test_apply_sell_reduces_and_removes_zero_quantity_holding():
    portfolio_id = await _create_portfolio()

    async with async_session() as db:
        await apply_buy(db, portfolio_id, "MSFT", 5, "USD")
        remaining = await apply_sell(db, portfolio_id, "msft", 2)
        assert remaining is not None
        assert remaining.quantity == 3

        removed = await apply_sell(db, portfolio_id, "MSFT", 3)
        await db.commit()

    assert removed is None

    async with async_session() as db:
        result = await db.execute(
            select(Holding).where(Holding.portfolio_id == portfolio_id, Holding.ticker == "MSFT")
        )
        assert result.scalar_one_or_none() is None


@pytest.mark.asyncio
async def test_replace_holdings_uses_new_live_holdings_only():
    portfolio_id = await _create_portfolio()

    async with async_session() as db:
        await apply_buy(db, portfolio_id, "TSLA", 1, "USD")
        await replace_holdings(
            db,
            portfolio_id,
            [
                QuantHolding(ticker="googl", quantity=4, currency="usd"),
                QuantHolding(ticker="cash", quantity=0, currency="USD"),
            ],
        )
        await db.commit()

    async with async_session() as db:
        result = await db.execute(select(Holding).where(Holding.portfolio_id == portfolio_id))
        holdings = result.scalars().all()

    assert [(h.ticker, h.quantity, h.currency) for h in holdings] == [("GOOGL", 4, "USD")]
    assert holdings_to_quant(holdings)[0].ticker == "GOOGL"

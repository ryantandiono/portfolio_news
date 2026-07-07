from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from portfolio_api.database import async_session
from portfolio_api.services.holdings import get_or_create_personal_portfolio, replace_holdings
from portfolio_bot import commands
from quant_engine.models import Holding as QuantHolding


class FakeMessage:
    def __init__(self) -> None:
        self.replies: list[str] = []

    async def reply_text(self, text: str) -> None:
        self.replies.append(text)


def fake_update(chat_id: int = 123) -> SimpleNamespace:
    message = FakeMessage()
    return SimpleNamespace(effective_chat=SimpleNamespace(id=chat_id), message=message)


def fake_context(*args: str) -> SimpleNamespace:
    return SimpleNamespace(args=list(args))


def test_parse_set_holdings_accepts_comma_separated_positions():
    holdings = commands.parse_set_holdings("aapl 10 usd, BTC-USD 0.5 USD")

    assert [(h.ticker, h.quantity, h.currency) for h in holdings] == [
        ("aapl", 10.0, "USD"),
        ("BTC-USD", 0.5, "USD"),
    ]


def test_parse_set_holdings_defaults_bare_crypto_to_usd():
    holdings = commands.parse_set_holdings("BTC 0.153")

    assert holdings[0].ticker == "BTC"
    assert holdings[0].quantity == 0.153
    assert holdings[0].currency == "USD"


@pytest.mark.asyncio
async def test_unauthorized_chat_is_rejected(monkeypatch):
    monkeypatch.setattr(commands.settings, "telegram_allowed_chat_id", 999)
    update = fake_update(chat_id=123)

    await commands.start(update, fake_context())

    assert update.message.replies == ["This bot is locked to the owner's Telegram chat."]


@pytest.mark.asyncio
async def test_report_uses_live_holdings_and_sends_email(monkeypatch):
    monkeypatch.setattr(commands.settings, "telegram_allowed_chat_id", 123)
    send_email = AsyncMock(return_value="recipient@gmail.com")
    monkeypatch.setattr(commands, "send_macro_report_email", send_email)

    async with async_session() as db:
        portfolio = await get_or_create_personal_portfolio(db)
        await replace_holdings(
            db,
            portfolio.id,
            [QuantHolding(ticker="URA", quantity=2, currency="USD")],
        )
        await db.commit()

    update = fake_update(chat_id=123)
    await commands.report(update, fake_context())

    send_email.assert_awaited_once()
    assert send_email.await_args.args[0][0].ticker == "URA"
    assert update.message.replies[-1] == "Report sent to recipient@gmail.com."

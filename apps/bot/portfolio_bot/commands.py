from __future__ import annotations

import asyncio
from collections.abc import Sequence
from typing import Any

from portfolio_api.config import settings
from portfolio_api.database import async_session
from portfolio_api.services.holdings import (
    apply_buy,
    apply_sell,
    get_live_holdings,
    get_or_create_personal_portfolio,
    holdings_to_quant,
    replace_holdings,
)
from portfolio_api.services.macro_email import send_macro_report_email
from portfolio_bot.formatting import (
    default_currency_for_ticker,
    format_quantity_holdings,
    format_valued_holdings,
)
from quant_engine.models import Holding as QuantHolding

HELP_TEXT = """Portfolio bot commands:
/holdings - Show live USD values and portfolio weights
/set TICKER QTY [CURRENCY], ... - Replace all holdings (QTY = shares/lots, not dollars)
/buy TICKER QTY [CURRENCY] - Add shares/lots to a position
/sell TICKER QTY - Reduce shares/lots (removed if zero)
/report - Send the Gmail macro report

Examples:
/set AAPL 10, MSFT 5, VTI 20
/buy AAPL 5
/sell MSFT 2"""


def _chat_id(update: Any) -> int | None:
    chat = getattr(update, "effective_chat", None)
    return getattr(chat, "id", None)


def is_authorized(update: Any) -> bool:
    allowed_chat_id = settings.telegram_allowed_chat_id
    return allowed_chat_id != 0 and _chat_id(update) == allowed_chat_id


async def reply(update: Any, text: str) -> None:
    if update.message is None:
        return
    await update.message.reply_text(text)


async def require_authorized(update: Any) -> bool:
    if is_authorized(update):
        return True
    await reply(update, "This bot is locked to the owner's Telegram chat.")
    return False


def parse_quantity(raw: str) -> float:
    try:
        quantity = float(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid quantity: {raw}") from exc
    if quantity <= 0:
        raise ValueError("Quantity must be greater than 0")
    return quantity


def parse_set_holdings(raw: str) -> list[QuantHolding]:
    if not raw.strip():
        raise ValueError("Usage: /set AAPL 10 USD, BTC-USD 0.5 USD")

    holdings: list[QuantHolding] = []
    for chunk in raw.split(","):
        parts = chunk.strip().split()
        if len(parts) not in {2, 3}:
            raise ValueError("Each holding must look like: TICKER QTY [CURRENCY]")
        ticker = parts[0]
        quantity = parse_quantity(parts[1])
        currency = default_currency_for_ticker(ticker, parts[2] if len(parts) == 3 else None)
        holdings.append(QuantHolding(ticker=ticker, quantity=quantity, currency=currency))

    if not holdings:
        raise ValueError("No holdings provided")
    return holdings


def format_holdings(holdings: Sequence[Any]) -> str:
    quant = [
        QuantHolding(
            ticker=h.ticker,
            quantity=h.quantity,
            currency=h.currency,
            name=getattr(h, "display_name", None),
            type=getattr(h, "asset_type", None),
        )
        for h in holdings
    ]
    return format_quantity_holdings(quant)


async def fetch_valued_holdings_text(holdings: list[QuantHolding]) -> str:
    return await asyncio.to_thread(format_valued_holdings, holdings)


async def start(update: Any, context: Any) -> None:
    if not await require_authorized(update):
        return
    await reply(update, HELP_TEXT)


async def holdings(update: Any, context: Any) -> None:
    if not await require_authorized(update):
        return
    async with async_session() as db:
        portfolio = await get_or_create_personal_portfolio(db)
        rows = await get_live_holdings(db, portfolio.id)
        quant_holdings = holdings_to_quant(rows)
    if not quant_holdings:
        await reply(update, "No holdings saved yet. Use /set or /buy to add positions.")
        return
    try:
        text = await fetch_valued_holdings_text(quant_holdings)
    except Exception as exc:
        await reply(update, f"Could not fetch live prices: {exc}")
        return
    await reply(update, text)


async def set_holdings(update: Any, context: Any) -> None:
    if not await require_authorized(update):
        return
    try:
        parsed = parse_set_holdings(" ".join(context.args))
        async with async_session() as db:
            portfolio = await get_or_create_personal_portfolio(db)
            await replace_holdings(db, portfolio.id, parsed)
            await db.commit()
            rows = await get_live_holdings(db, portfolio.id)
    except ValueError as exc:
        await reply(update, str(exc))
        return
    await reply(update, "Portfolio replaced.\n" + format_holdings(rows))


async def buy(update: Any, context: Any) -> None:
    if not await require_authorized(update):
        return
    if len(context.args) not in {2, 3}:
        await reply(update, "Usage: /buy AAPL 5 USD")
        return

    ticker = context.args[0]
    currency = default_currency_for_ticker(
        ticker,
        context.args[2] if len(context.args) == 3 else None,
    )
    try:
        quantity = parse_quantity(context.args[1])
        async with async_session() as db:
            portfolio = await get_or_create_personal_portfolio(db)
            await apply_buy(db, portfolio.id, ticker, quantity, currency)
            await db.commit()
            rows = await get_live_holdings(db, portfolio.id)
    except ValueError as exc:
        await reply(update, str(exc))
        return
    await reply(update, "Bought position updated.\n" + format_holdings(rows))


async def sell(update: Any, context: Any) -> None:
    if not await require_authorized(update):
        return
    if len(context.args) != 2:
        await reply(update, "Usage: /sell AAPL 3")
        return

    try:
        quantity = parse_quantity(context.args[1])
        async with async_session() as db:
            portfolio = await get_or_create_personal_portfolio(db)
            await apply_sell(db, portfolio.id, context.args[0], quantity)
            await db.commit()
            rows = await get_live_holdings(db, portfolio.id)
    except ValueError as exc:
        await reply(update, str(exc))
        return
    await reply(update, "Sold position updated.\n" + format_holdings(rows))


async def report(update: Any, context: Any) -> None:
    if not await require_authorized(update):
        return

    await reply(update, "Building your macro report now. I will email it when ready.")
    try:
        async with async_session() as db:
            portfolio = await get_or_create_personal_portfolio(db)
            rows = await get_live_holdings(db, portfolio.id)
            holdings_for_report = holdings_to_quant(rows)
        if not holdings_for_report:
            await reply(update, "No holdings saved yet. Use /set or /buy before /report.")
            return
        recipient = await send_macro_report_email(holdings_for_report)
    except RuntimeError as exc:
        await reply(update, str(exc))
        return
    except Exception as exc:
        await reply(update, f"Report failed: {exc}")
        return

    await reply(update, f"Report sent to {recipient}.")

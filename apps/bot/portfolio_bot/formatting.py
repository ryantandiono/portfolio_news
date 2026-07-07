"""Telegram-friendly portfolio summaries."""

from __future__ import annotations

from quant_engine import run_analysis
from quant_engine.data.symbols import crypto_base_symbol, normalize_market_ticker
from quant_engine.models import Holding, PortfolioInput


def default_currency_for_ticker(ticker: str, currency: str | None = None) -> str:
    if currency:
        return currency.strip().upper()
    if ticker.strip().upper().endswith(".JK"):
        return "IDR"
    return "USD"


def quantity_label(ticker: str, quantity: float) -> str:
    normalized = normalize_market_ticker(ticker)
    crypto_base = crypto_base_symbol(normalized)
    if crypto_base:
        return f"{quantity:g} {crypto_base}"
    if normalized.endswith(".JK"):
        lot_word = "lot" if quantity == 1 else "lots"
        return f"{quantity:g} {lot_word} (100 shares each)"
    unit_word = "share" if quantity == 1 else "shares"
    return f"{quantity:g} {unit_word}"


def format_quantity_holdings(holdings: list[Holding]) -> str:
    if not holdings:
        return "No holdings saved yet. Use /set or /buy to add positions."

    lines = ["Stored quantities (share/lot counts, not USD):"]
    for holding in holdings:
        lines.append(f"- {holding.ticker}: {quantity_label(holding.ticker, holding.quantity)}")
    return "\n".join(lines)


def format_valued_holdings(holdings: list[Holding]) -> str:
    if not holdings:
        return "No holdings saved yet. Use /set or /buy to add positions."

    result = run_analysis(
        PortfolioInput(holdings=holdings),
        include_monte_carlo=False,
        include_scenarios=False,
    )

    ranked = sorted(
        holdings,
        key=lambda h: result.assets[h.ticker].weight if h.ticker in result.assets else 0.0,
        reverse=True,
    )

    lines = [f"Portfolio total: ${result.total_usd:,.2f}", ""]
    for holding in ranked:
        metrics = result.assets.get(holding.ticker)
        qty = quantity_label(holding.ticker, holding.quantity)
        if metrics is None:
            lines.append(f"- {holding.ticker}: {qty} — price unavailable")
            continue
        weight_pct = metrics.weight * 100
        lines.append(
            f"- {holding.ticker}: {qty} — ${metrics.mtm_usd:,.2f} ({weight_pct:.1f}%)"
        )

    return "\n".join(lines)

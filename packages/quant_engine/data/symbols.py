"""Ticker normalization helpers shared by bot input and market data fetches."""

from __future__ import annotations

CRYPTO_USD_SYMBOLS = {
    "ADA",
    "AVAX",
    "BCH",
    "BNB",
    "BTC",
    "DOGE",
    "DOT",
    "ETH",
    "LINK",
    "LTC",
    "MATIC",
    "PAXG",
    "POL",
    "SOL",
    "USDC",
    "USDT",
    "XRP",
}


def normalize_market_ticker(ticker: str) -> str:
    """Return the Yahoo Finance ticker used for pricing and storage."""
    symbol = ticker.strip().upper()
    if symbol.endswith("/USD"):
        return f"{symbol.removesuffix('/USD')}-USD"
    if symbol in CRYPTO_USD_SYMBOLS:
        return f"{symbol}-USD"
    return symbol


def crypto_base_symbol(ticker: str) -> str | None:
    """Return BTC from BTC or BTC-USD when it is a supported crypto symbol."""
    symbol = ticker.strip().upper()
    base = symbol.removesuffix("-USD")
    if base in CRYPTO_USD_SYMBOLS and symbol in {base, f"{base}-USD"}:
        return base
    return None

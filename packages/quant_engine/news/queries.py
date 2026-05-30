"""News search query helpers per holding type."""

from __future__ import annotations

from quant_engine.models import Holding

# Yahoo-style crypto pairs → clearer GNews queries (RSS often lags spot).
_CRYPTO_TICKER_QUERIES: dict[str, str] = {
    "BTC-USD": "Bitcoin price cryptocurrency",
    "ETH-USD": "Ethereum price cryptocurrency",
    "SOL-USD": "Solana price cryptocurrency",
}


def news_search_query(holding: Holding) -> str:
    """Build a GNews query optimized for the ticker (not only display name)."""
    ticker = holding.ticker.strip().upper()
    if ticker in _CRYPTO_TICKER_QUERIES:
        return _CRYPTO_TICKER_QUERIES[ticker]
    if ticker.endswith("-USD") and len(ticker) > 4:
        base = ticker.removesuffix("-USD")
        return f"{base} cryptocurrency price"
    if holding.name and holding.name.strip():
        return holding.name.strip()
    return ticker

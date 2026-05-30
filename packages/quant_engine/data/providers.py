"""Market data provider abstraction (Phase 5). Default: yfinance."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Protocol

import pandas as pd
import yfinance as yf


class MarketDataProvider(Protocol):
    def fetch_history(self, ticker: str, period: str) -> pd.Series:
        """Return Close price series with timezone-stripped DatetimeIndex."""
        ...


class YFinanceProvider:
    """Default provider using yfinance."""

    def fetch_history(self, ticker: str, period: str = "60d") -> pd.Series:
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period)
        if hist.empty or "Close" not in hist.columns:
            return pd.Series(dtype=float)
        series = hist["Close"].copy()
        series.index = pd.to_datetime(series.index).tz_localize(None).normalize()
        return series

    def fetch_fx_rate(self, pair: str = "IDR=X") -> float | None:
        hist = self.fetch_history(pair, period="5d")
        if hist.empty:
            return None
        return float(hist.iloc[-1])

    def ticker_currency(self, ticker: str) -> str:
        try:
            return yf.Ticker(ticker).info.get("currency", "USD") or "USD"
        except Exception:
            return "USD"


_provider: MarketDataProvider | None = None


def get_market_data_provider() -> YFinanceProvider:
    global _provider
    if _provider is None:
        _provider = YFinanceProvider()
    return _provider


def set_market_data_provider(provider: MarketDataProvider) -> None:
    global _provider
    _provider = provider  # type: ignore[assignment]

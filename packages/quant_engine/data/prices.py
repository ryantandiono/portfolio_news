"""Fetch and align price time series per Portfolio Analyzer §4."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd

from quant_engine.data.providers import YFinanceProvider, get_market_data_provider
from quant_engine.data.symbols import normalize_market_ticker


def normalize_index_to_string_dates(series: pd.Series) -> pd.Series:
    series = series.copy()
    series.index = pd.to_datetime(series.index).tz_localize(None).normalize().astype(str)
    return series


def _series_from_cache_payload(payload: dict) -> pd.Series | None:
    raw = payload.get("series")
    if not raw:
        return None
    return pd.Series(raw)


def _fetch_one_ticker(
    ticker: str,
    period: str,
    provider: YFinanceProvider,
    cached: dict[str, dict] | None,
) -> tuple[str, pd.Series | None]:
    if cached and ticker in cached:
        series = _series_from_cache_payload(cached[ticker])
        if series is not None and not series.empty:
            return ticker, normalize_index_to_string_dates(series)
    try:
        hist = provider.fetch_history(normalize_market_ticker(ticker), period=period)
        if hist.empty:
            return ticker, None
        return ticker, normalize_index_to_string_dates(hist)
    except Exception:
        return ticker, None


def fetch_close_prices(
    tickers: list[str],
    period: str = "60d",
    provider: YFinanceProvider | None = None,
    cached_by_ticker: dict[str, dict] | None = None,
    max_workers: int = 5,
) -> tuple[pd.DataFrame, list[str], dict[str, dict]]:
    """
    Fetch Close prices for tickers. Returns DataFrame, failed tickers, and fetched series for cache.
    """
    provider = provider or get_market_data_provider()
    close_prices = pd.DataFrame()
    failed: list[str] = []
    fetched_series: dict[str, dict] = {}

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(_fetch_one_ticker, t, period, provider, cached_by_ticker): t for t in tickers
        }
        for fut in as_completed(futures):
            ticker, series = fut.result()
            if series is None or series.empty:
                failed.append(ticker)
            else:
                close_prices[ticker] = series
                if not cached_by_ticker or ticker not in (cached_by_ticker or {}):
                    fetched_series[ticker] = {"series": series.to_dict()}

    return close_prices, failed, fetched_series


def align_close_prices(close_prices: pd.DataFrame) -> pd.DataFrame:
    """Outer join alignment with forward-fill then backward-fill."""
    if close_prices.empty:
        return close_prices
    return close_prices.ffill().bfill()


def fetch_long_history(
    tickers: list[str],
    period: str = "5y",
    provider: YFinanceProvider | None = None,
    cached_by_ticker: dict[str, dict] | None = None,
    max_workers: int = 5,
) -> tuple[pd.DataFrame, dict[str, dict]]:
    provider = provider or get_market_data_provider()
    frames: dict[str, pd.Series] = {}
    fetched_series: dict[str, dict] = {}

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(_fetch_one_ticker, t, period, provider, cached_by_ticker): t for t in tickers
        }
        for fut in as_completed(futures):
            ticker, series = fut.result()
            if series is not None and not series.empty:
                s = series.copy()
                s.index = pd.to_datetime(s.index)
                frames[ticker] = s
                if not cached_by_ticker or ticker not in (cached_by_ticker or {}):
                    fetched_series[ticker] = {
                        "series": {str(k): float(v) for k, v in s.items()}
                    }

    if not frames:
        return pd.DataFrame(), fetched_series
    df = pd.DataFrame(frames)
    df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
    return df.ffill().bfill(), fetched_series

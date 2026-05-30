"""Mark-to-market: USD values first, then decimal weights."""

from __future__ import annotations

import pandas as pd

from quant_engine.data.providers import YFinanceProvider, get_market_data_provider
from quant_engine.models import AssetMetrics, Holding

# Fallback when IDR=X unavailable: ~15,625 IDR per USD
IDR_PER_USD_FALLBACK = 1.0 / 0.000064
JK_LOT_MULTIPLIER = 100.0


def _fetch_idr_per_usd(provider: YFinanceProvider) -> float:
    """IDR quoted per 1 USD (Yahoo IDR=X / USDIDR=X, typically ~15k–20k)."""
    rate = provider.fetch_fx_rate("IDR=X") or provider.fetch_fx_rate("USDIDR=X")
    if rate and rate > 100:
        return float(rate)
    return IDR_PER_USD_FALLBACK


def _usd_per_unit_foreign(provider: YFinanceProvider, currency: str) -> float | None:
    """USD per 1 unit of foreign currency (e.g. EURUSD=X ~1.16)."""
    pair = f"{currency.upper()}USD=X"
    rate = provider.fetch_fx_rate(pair)
    if rate and 0 < rate < 50:
        return float(rate)
    return None


def _foreign_per_usd(provider: YFinanceProvider, currency: str) -> float | None:
    """Foreign currency units per 1 USD (e.g. IDR ~17738, JPY ~150)."""
    c = currency.upper()
    for pair in (f"USD{c}=X", f"{c}=X"):
        rate = provider.fetch_fx_rate(pair)
        if rate and rate > 50:
            return float(rate)
    return None


def native_amount_to_usd(
    amount: float,
    currency: str,
    provider: YFinanceProvider,
    *,
    idr_per_usd: float | None = None,
) -> float:
    """Convert an amount in `currency` to USD."""
    c = currency.upper()
    if c == "USD":
        return amount

    usd_per_unit = _usd_per_unit_foreign(provider, c)
    if usd_per_unit:
        return amount * usd_per_unit

    foreign_per_usd = _foreign_per_usd(provider, c)
    if c == "IDR" and foreign_per_usd is None:
        foreign_per_usd = idr_per_usd or _fetch_idr_per_usd(provider)
    if foreign_per_usd and foreign_per_usd > 0:
        return amount / foreign_per_usd

    return amount


def price_to_usd_per_unit(
    ticker: str,
    latest_price: float,
    currency: str,
    provider: YFinanceProvider | None = None,
    *,
    idr_per_usd: float | None = None,
) -> float:
    """Convert native quote to USD per quantity unit (lot for .JK, share otherwise)."""
    provider = provider or get_market_data_provider()

    if ticker.endswith(".JK"):
        # Yahoo quotes Indonesian listings in IDR per share; quantity is lots (100 shares).
        idr_rate = idr_per_usd or _fetch_idr_per_usd(provider)
        native_idr_per_lot = latest_price * JK_LOT_MULTIPLIER
        return native_idr_per_lot / idr_rate

    return native_amount_to_usd(latest_price, currency, provider, idr_per_usd=idr_per_usd)


def compute_mtm_and_weights(
    holdings: list[Holding],
    close_prices: pd.DataFrame,
    provider: YFinanceProvider | None = None,
) -> tuple[float, dict[str, AssetMetrics]]:
    provider = provider or get_market_data_provider()
    has_jk = any(h.ticker.endswith(".JK") for h in holdings)
    idr_per_usd = _fetch_idr_per_usd(provider) if has_jk else None

    mtm_values: dict[str, float] = {}
    latest_prices: dict[str, float] = {}
    quantities: dict[str, float] = {h.ticker: h.quantity for h in holdings}

    for h in holdings:
        ticker = h.ticker
        if ticker not in close_prices.columns:
            continue
        series = close_prices[ticker].dropna()
        if series.empty:
            continue
        latest_price = float(series.iloc[-1])
        usd_per_unit = price_to_usd_per_unit(
            ticker, latest_price, h.currency, provider, idr_per_usd=idr_per_usd
        )
        mtm = usd_per_unit * quantities[ticker]
        mtm_values[ticker] = mtm
        latest_prices[ticker] = latest_price

    total_usd = sum(mtm_values.values())
    if total_usd <= 0:
        raise ValueError("Total portfolio value is zero; check holdings and price data.")

    assets: dict[str, AssetMetrics] = {}
    for h in holdings:
        ticker = h.ticker
        if ticker not in mtm_values:
            continue
        series = close_prices[ticker].dropna()
        change_pct = 0.0
        if len(series) >= 2:
            prev_close = float(series.iloc[-2])
            latest = latest_prices[ticker]
            if prev_close:
                change_pct = ((latest - prev_close) / prev_close) * 100.0

        weight = mtm_values[ticker] / total_usd
        assets[ticker] = AssetMetrics(
            price=round(latest_prices[ticker], 6),
            change_pct=round(change_pct, 4),
            weight=round(weight, 6),
            mtm_usd=round(mtm_values[ticker], 2),
        )

    return round(total_usd, 2), assets

"""Correlation, covariance, and annualized portfolio volatility."""

from __future__ import annotations

import math

import pandas as pd

from quant_engine.models import AssetMetrics, RiskMetrics


def compute_risk_metrics(
    close_prices: pd.DataFrame,
    assets: dict[str, AssetMetrics],
    tickers: list[str],
) -> RiskMetrics:
    returns_df = pd.DataFrame()
    for ticker in tickers:
        if ticker not in close_prices.columns:
            continue
        series = close_prices[ticker].dropna()
        if len(series) > 1:
            returns_df[ticker] = series.astype(float).pct_change().dropna()

    if returns_df.empty:
        return RiskMetrics(correlation_matrix={}, volatility_pct=0.0)

    corr = returns_df.corr().round(4)
    cov = (returns_df.cov() * 252).round(6)

    weights = pd.Series({t: assets[t].weight for t in tickers if t in assets})
    aligned = returns_df[list(weights.index)].dropna(how="any")
    port_returns = (aligned * weights).sum(axis=1)

    vol_pct = 0.0
    if len(port_returns.dropna()) > 1:
        vol_pct = round(float(port_returns.std() * math.sqrt(252) * 100), 4)

    return RiskMetrics(
        correlation_matrix=corr.to_dict(),
        covariance_matrix=cov.to_dict(),
        volatility_pct=vol_pct,
    )

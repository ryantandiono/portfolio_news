"""Geometric Brownian Motion Monte Carlo for portfolio paths."""

from __future__ import annotations

import numpy as np
import pandas as pd

from quant_engine.models import AssetMetrics, MonteCarloPath


def run_monte_carlo(
    long_prices: pd.DataFrame,
    assets: dict[str, AssetMetrics],
    tickers: list[str],
    horizon_years: int = 10,
    n_simulations: int = 1000,
    trading_days_per_year: int = 252,
) -> MonteCarloPath:
    weights = np.array([assets[t].weight for t in tickers if t in assets and t in long_prices.columns])
    cols = [t for t in tickers if t in long_prices.columns and t in assets]
    if len(cols) == 0:
        raise ValueError("No overlapping tickers for Monte Carlo")

    prices = long_prices[cols].astype(float).dropna(how="any")
    returns = prices.pct_change().dropna()
    if returns.empty:
        raise ValueError("Insufficient return history for Monte Carlo")

    w = np.array([assets[t].weight for t in cols])
    w = w / w.sum()
    port_returns = returns.dot(w)
    mu = float(port_returns.mean()) * trading_days_per_year
    sigma = float(port_returns.std()) * np.sqrt(trading_days_per_year)

    total_usd = sum(assets[t].mtm_usd for t in cols)
    n_days = horizon_years * trading_days_per_year
    dt = 1.0 / trading_days_per_year

    paths = np.zeros((n_simulations, n_days + 1))
    paths[:, 0] = total_usd

    for sim in range(n_simulations):
        for day in range(1, n_days + 1):
            z = np.random.standard_normal()
            growth = (mu - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * z
            paths[sim, day] = paths[sim, day - 1] * np.exp(growth)

    sample_years = list(range(1, horizon_years + 1))
    p10, p50, p90 = [], [], []
    for year in sample_years:
        idx = min(year * trading_days_per_year, n_days)
        terminal = paths[:, idx]
        p10.append(round(float(np.percentile(terminal, 10)), 2))
        p50.append(round(float(np.percentile(terminal, 50)), 2))
        p90.append(round(float(np.percentile(terminal, 90)), 2))

    return MonteCarloPath(years=sample_years, p10=p10, p50=p50, p90=p90)

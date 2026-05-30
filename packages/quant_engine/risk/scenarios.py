"""Predefined macro scenarios applied via correlations and betas."""

from __future__ import annotations

import pandas as pd

from quant_engine.models import AssetMetrics, ScenarioResult

PREDEFINED_SCENARIOS: dict[str, dict] = {
    "us_equity_crash": {
        "label": "US Equities -20%",
        "market_shock": -0.20,
        "factor": "equity",
    },
    "tech_crash": {
        "label": "Tech Stocks -25%",
        "market_shock": -0.25,
        "factor": "growth",
    },
    "oil_rally": {
        "label": "Oil +15%",
        "market_shock": 0.15,
        "factor": "commodity",
    },
    "rates_up": {
        "label": "Yields +50bps",
        "market_shock": -0.05,
        "factor": "rates",
    },
}

_SCENARIO_BASE_NAMES: dict[str, str] = {
    "us_equity_crash": "US Equities",
    "tech_crash": "Tech Stocks",
    "oil_rally": "Oil",
    "rates_up": "Yields",
}

# Rough sector/factor tags for scenario mapping
TICKER_FACTOR_HINTS: dict[str, str] = {
    "BTC-USD": "growth",
    "ETH-USD": "growth",
    "URA": "commodity",
    "TLT": "rates",
    "IEF": "rates",
}


def format_scenario_label(scenario_id: str, shock: float) -> str:
    """Build a display label from scenario id and shock (decimal, e.g. -0.25)."""
    base = _SCENARIO_BASE_NAMES.get(scenario_id, scenario_id.replace("_", " ").title())
    pct = shock * 100
    if pct >= 0:
        return f"{base} +{pct:.0f}%"
    return f"{base} {pct:.0f}%"


def list_scenario_catalog() -> list[dict]:
    return [
        {
            "id": sid,
            "label": meta["label"],
            "default_shock_pct": round(meta["market_shock"] * 100, 2),
            "factor": meta["factor"],
        }
        for sid, meta in PREDEFINED_SCENARIOS.items()
    ]


def _asset_beta_to_market(ticker: str, returns: pd.DataFrame, market_proxy: str | None) -> float:
    if market_proxy and market_proxy in returns.columns and ticker in returns.columns:
        m = returns[market_proxy]
        a = returns[ticker]
        aligned = pd.concat([a, m], axis=1).dropna()
        if len(aligned) < 10:
            return 1.0
        cov = aligned.cov().iloc[0, 1]
        var = aligned.iloc[:, 1].var()
        return float(cov / var) if var else 1.0
    return 1.0


def run_scenario_analysis(
    close_prices: pd.DataFrame,
    assets: dict[str, AssetMetrics],
    tickers: list[str],
    scenario_ids: list[str] | None = None,
    shock_overrides: dict[str, float] | None = None,
) -> list[ScenarioResult]:
    returns_df = pd.DataFrame()
    for ticker in tickers:
        if ticker not in close_prices.columns:
            continue
        s = close_prices[ticker].dropna().astype(float)
        if len(s) > 1:
            returns_df[ticker] = s.pct_change().dropna()

    if returns_df.empty:
        return []

    corr = returns_df.corr()
    market_proxy = "URA" if "URA" in returns_df.columns else returns_df.columns[0]
    ids = scenario_ids or list(PREDEFINED_SCENARIOS.keys())
    overrides = shock_overrides or {}
    results: list[ScenarioResult] = []

    for sid in ids:
        if sid not in PREDEFINED_SCENARIOS:
            continue
        meta = PREDEFINED_SCENARIOS[sid]
        default_shock = meta["market_shock"]
        shock = overrides[sid] if sid in overrides else default_shock
        label = (
            format_scenario_label(sid, shock)
            if sid in overrides
            else meta["label"]
        )
        factor = meta["factor"]
        asset_changes: dict[str, float] = {}
        portfolio_delta = 0.0

        for ticker in tickers:
            if ticker not in assets:
                continue
            beta = _asset_beta_to_market(ticker, returns_df, market_proxy)
            hint = TICKER_FACTOR_HINTS.get(ticker, factor)
            factor_mult = 1.2 if hint == factor else 0.8 if factor != "equity" else 1.0

            if market_proxy in corr.columns and ticker in corr.columns:
                rho = float(corr.loc[ticker, market_proxy]) if ticker != market_proxy else 1.0
            else:
                rho = 0.5

            expected = shock * beta * factor_mult * (0.5 + 0.5 * rho)
            asset_changes[ticker] = round(expected * 100, 2)
            portfolio_delta += assets[ticker].weight * expected

        results.append(
            ScenarioResult(
                scenario_id=sid,
                label=label,
                portfolio_change_pct=round(portfolio_delta * 100, 2),
                asset_changes_pct=asset_changes,
            )
        )

    return results

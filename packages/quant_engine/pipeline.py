"""Main analysis entry point."""

from __future__ import annotations

import hashlib
from typing import Any

import pandas as pd

from quant_engine.data.prices import align_close_prices, fetch_close_prices, fetch_long_history
from quant_engine.models import AnalysisResult, PortfolioInput
from quant_engine.news.fetch import fetch_portfolio_news
from quant_engine.news.summarize import summarize_news_sentiment
from quant_engine.risk.metrics import compute_risk_metrics
from quant_engine.risk.monte_carlo import run_monte_carlo
from quant_engine.risk.scenarios import run_scenario_analysis
from quant_engine.valuation.mtm import compute_mtm_and_weights


def portfolio_snapshot_hash(portfolio: PortfolioInput) -> str:
    payload = portfolio.model_dump_json()
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def run_analysis(
    portfolio: PortfolioInput,
    *,
    include_monte_carlo: bool = False,
    include_scenarios: bool = True,
    include_news: bool = False,
    include_sentiment: bool = False,
    scenario_ids: list[str] | None = None,
    shock_overrides: dict[str, float] | None = None,
    risk_period: str = "60d",
    cached_close_60d: dict[str, Any] | None = None,
    cached_close_5y: dict[str, Any] | None = None,
) -> AnalysisResult:
    tickers = [h.ticker.strip() for h in portfolio.holdings if h.ticker.strip()]
    if not tickers:
        raise ValueError("Portfolio must contain at least one ticker")

    close_raw, failed, fetched_60d = fetch_close_prices(
        tickers, period=risk_period, cached_by_ticker=cached_close_60d
    )
    if close_raw.empty:
        raise ValueError(f"No price data for tickers. Failed: {failed}")

    close_prices = align_close_prices(close_raw)
    total_usd, assets = compute_mtm_and_weights(portfolio.holdings, close_prices)
    risk = compute_risk_metrics(close_prices, assets, tickers)

    monte_carlo = None
    fetched_5y: dict[str, dict] = {}
    if include_monte_carlo:
        long_hist, fetched_5y = fetch_long_history(tickers, period="5y", cached_by_ticker=cached_close_5y)
        if not long_hist.empty:
            monte_carlo = run_monte_carlo(long_hist, assets, tickers)

    scenarios = (
        run_scenario_analysis(
            close_prices,
            assets,
            tickers,
            scenario_ids=scenario_ids,
            shock_overrides=shock_overrides,
        )
        if include_scenarios
        else []
    )

    raw_news = fetch_portfolio_news(portfolio.holdings) if include_news else {}

    sentiment_html = None
    if include_sentiment and raw_news:
        sentiment_html = summarize_news_sentiment(raw_news)

    return AnalysisResult(
        total_usd=total_usd,
        assets=assets,
        risk_metrics=risk,
        monte_carlo=monte_carlo,
        scenarios=scenarios,
        raw_news=raw_news,
        news_sentiment_html=sentiment_html,
        metadata={
            "failed_tickers": failed,
            "snapshot_hash": portfolio_snapshot_hash(portfolio),
            "cached_series_60d": fetched_60d,
            "cached_series_5y": fetched_5y,
        },
    )

"""AI sentiment synthesis for portfolio tickers via Qwen."""

from __future__ import annotations

import json

from quant_engine.models import NewsArticle
from quant_engine.news.prompts import (
    INSTITUTIONAL_MACRO_EMAIL_SYSTEM,
    MACRO_SENTIMENT_HTML_SYSTEM,
)
from quant_engine.news.qwen_client import qwen_chat


def _news_payload(raw_news: dict[str, list[NewsArticle]]) -> str:
    payload = {k: [a.model_dump() for a in v] for k, v in raw_news.items()}
    return json.dumps(payload)


def _price_sanity_bounds(live_market_data: dict[str, dict]) -> dict[str, dict]:
    """Per-ticker outlier thresholds for headline price-target sanity checks."""
    bounds: dict[str, dict] = {}
    for ticker, metrics in live_market_data.items():
        if not isinstance(metrics, dict):
            continue
        spot = metrics.get("price_usd")
        if spot is None:
            continue
        try:
            spot_f = float(spot)
        except (TypeError, ValueError):
            continue
        if spot_f <= 0:
            continue
        bounds[ticker] = {
            "spot_usd": round(spot_f, 6),
            "bear_outlier_below_usd": round(spot_f * 0.25, 2),
            "bull_outlier_above_usd": round(spot_f * 6.0, 2),
            "notes": (
                "Suppress headline dollar targets below bear_outlier_below_usd "
                "(>75% drop) or above bull_outlier_above_usd (>500% gain vs spot)."
            ),
        }
    return bounds


def _enrich_portfolio_context(portfolio_context: dict) -> dict:
    """Ensure tickers and benchmark ratio fields are present for the LLM payload."""
    enriched = dict(portfolio_context)
    holdings = enriched.get("holdings") or []
    if "tickers" not in enriched:
        enriched["tickers"] = [
            h["ticker"] if isinstance(h, dict) else getattr(h, "ticker", "")
            for h in holdings
        ]
    vol = enriched.get("volatility_pct")
    benchmark = enriched.get("benchmark_volatility_pct")
    if vol is not None and benchmark and benchmark > 0:
        enriched.setdefault(
            "volatility_vs_benchmark_ratio",
            round(float(vol) / float(benchmark), 2),
        )
    live_market_data = enriched.get("live_market_data") or {}
    if live_market_data:
        enriched["price_sanity_bounds"] = _price_sanity_bounds(live_market_data)
    if live_market_data and "report_as_of_utc" not in enriched:
        from datetime import datetime, timezone

        enriched["report_as_of_utc"] = datetime.now(timezone.utc).isoformat()
    return enriched


def summarize_news_sentiment(
    raw_news: dict[str, list[NewsArticle]],
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
) -> str:
    if not raw_news:
        return "<ul></ul>"

    content = qwen_chat(
        MACRO_SENTIMENT_HTML_SYSTEM,
        _news_payload(raw_news),
        api_key=api_key,
        base_url=base_url,
        model=model,
    )
    if not content:
        return "<ul><li>News sentiment unavailable (set QWEN_API_KEY).</li></ul>"
    return content


def summarize_macro_report_html(
    raw_news: dict[str, list[NewsArticle]],
    portfolio_context: dict,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
) -> str:
    """Full macro briefing as HTML for email reports."""
    if not raw_news:
        return "<p>No news available for the current holdings.</p>"

    portfolio = _enrich_portfolio_context(portfolio_context)
    user_content = json.dumps(
        {
            "portfolio": portfolio,
            "news_by_ticker": {k: [a.model_dump() for a in v] for k, v in raw_news.items()},
        }
    )
    content = qwen_chat(
        INSTITUTIONAL_MACRO_EMAIL_SYSTEM,
        user_content,
        api_key=api_key,
        base_url=base_url,
        model=model,
    )
    if not content:
        return (
            "<p>Macro report unavailable. Set <code>QWEN_API_KEY</code> in "
            "<code>.env</code> to enable AI briefings.</p>"
        )
    return content

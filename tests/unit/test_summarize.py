"""Unit tests for Qwen-backed news summarization."""

from unittest.mock import patch

from quant_engine.models import NewsArticle
from quant_engine.news.prompts import ANALYTICAL_GUARDRAILS, INSTITUTIONAL_MACRO_EMAIL_SYSTEM
from quant_engine.news.summarize import (
    _enrich_portfolio_context,
    _price_sanity_bounds,
    summarize_macro_report_html,
    summarize_news_sentiment,
)

SAMPLE_NEWS = {
    "URA": [
        NewsArticle(
            title="Uranium demand rises",
            url="https://example.com/1",
            published_date="2025-01-01",
            description="Utilities expand nuclear capacity.",
        )
    ]
}


@patch("quant_engine.news.summarize.qwen_chat")
def test_summarize_news_sentiment_returns_html(mock_chat):
    mock_chat.return_value = "<ul><li>URA: positive.</li></ul>"
    result = summarize_news_sentiment(SAMPLE_NEWS, api_key="test-key")
    assert result.startswith("<ul>")


@patch("quant_engine.news.summarize.qwen_chat")
def test_summarize_macro_report_html_uses_institutional_prompt(mock_chat):
    mock_chat.return_value = (
        "<h2>1. [BLUF] Executive Action Summary</h2>"
        "<table><tr><td>Portfolio Risk Rating</td><td>Balanced</td></tr></table>"
        "<h2>2. Macro Dynamics & Asset Impact</h2>"
        "<p>Headline [Reuters - 2h ago]</p>"
        "<h2>3. Quant Risk Context & Action Matrix</h2>"
        "<table><tr><td>URA</td><td>bear</td><td>bull</td></tr></table>"
    )
    ctx = {
        "total_usd": 50000,
        "volatility_pct": 18.2,
        "benchmark_volatility_pct": 16.0,
        "volatility_vs_benchmark_ratio": 1.14,
        "holdings": [{"ticker": "URA", "quantity": 10, "currency": "USD", "name": "Uranium ETF"}],
        "tickers": ["URA"],
        "live_market_data": {
            "URA": {"price_usd": 42.5, "change_pct_1d": 1.2, "mtm_usd": 425.0, "weight": 0.5},
        },
        "report_as_of_utc": "2026-05-23T12:00:00+00:00",
    }
    result = summarize_macro_report_html(SAMPLE_NEWS, ctx, api_key="test-key")
    assert "[BLUF]" in result
    mock_chat.assert_called_once()
    system_prompt = mock_chat.call_args[0][0]
    assert system_prompt == INSTITUTIONAL_MACRO_EMAIL_SYSTEM
    assert ANALYTICAL_GUARDRAILS in system_prompt
    assert "Portfolio Nexus" in system_prompt
    assert "price_sanity_bounds" in system_prompt
    assert "Trigger Matrix" in system_prompt
    assert "Reuters" in system_prompt
    assert "live_market_data" in system_prompt
    user_payload = mock_chat.call_args[0][1]
    assert "live_market_data" in user_payload
    assert "price_sanity_bounds" in user_payload
    assert "report_as_of_utc" in user_payload
    assert "benchmark_volatility_pct" in user_payload
    assert "volatility_vs_benchmark_ratio" in user_payload
    assert '"tickers"' in user_payload


def test_price_sanity_bounds_flags_extreme_targets():
    bounds = _price_sanity_bounds(
        {"BTC-USD": {"price_usd": 59000.0, "change_pct_1d": 1.0}}
    )
    assert bounds["BTC-USD"]["spot_usd"] == 59000.0
    assert bounds["BTC-USD"]["bear_outlier_below_usd"] == 14750.0
    assert bounds["BTC-USD"]["bull_outlier_above_usd"] == 354000.0


def test_enrich_portfolio_context_adds_price_sanity_bounds():
    ctx = _enrich_portfolio_context(
        {
            "live_market_data": {"URA": {"price_usd": 40.0}},
            "report_as_of_utc": "2026-01-01T00:00:00+00:00",
        }
    )
    assert ctx["price_sanity_bounds"]["URA"]["bear_outlier_below_usd"] == 10.0

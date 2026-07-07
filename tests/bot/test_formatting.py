from unittest.mock import patch

from portfolio_bot.formatting import (
    default_currency_for_ticker,
    format_valued_holdings,
    quantity_label,
)
from quant_engine.models import AssetMetrics, AnalysisResult, Holding, RiskMetrics


def test_default_currency_for_jk_ticker():
    assert default_currency_for_ticker("BBCA.JK") == "IDR"
    assert default_currency_for_ticker("URA") == "USD"


def test_quantity_label_uses_lots_for_jk():
    assert "lots" in quantity_label("BBCA.JK", 86)


def test_quantity_label_uses_crypto_units():
    assert quantity_label("BTC", 0.153) == "0.153 BTC"
    assert quantity_label("BTC-USD", 0.153) == "0.153 BTC"


@patch("portfolio_bot.formatting.run_analysis")
def test_format_valued_holdings_shows_usd_and_weights(mock_run_analysis):
    mock_run_analysis.return_value = AnalysisResult(
        total_usd=1000.0,
        assets={
            "URA": AssetMetrics(price=10.0, change_pct=1.0, weight=0.6, mtm_usd=600.0),
            "BTC-USD": AssetMetrics(price=40000.0, change_pct=2.0, weight=0.4, mtm_usd=400.0),
        },
        risk_metrics=RiskMetrics(
            correlation_matrix={},
            volatility_pct=20.0,
        ),
    )

    text = format_valued_holdings(
        [
            Holding(ticker="URA", quantity=15, currency="USD"),
            Holding(ticker="BTC-USD", quantity=0.01, currency="USD"),
        ]
    )

    assert "Portfolio total: $1,000.00" in text
    assert "URA" in text
    assert "$600.00 (60.0%)" in text
    assert "BTC-USD" in text
    assert "$400.00 (40.0%)" in text

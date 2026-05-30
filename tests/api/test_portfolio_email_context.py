"""Tests for macro email live market context helpers."""

from portfolio_api.services.macro_email import live_market_data_from_analysis


def test_live_market_data_from_analysis():
    result = {
        "assets": {
            "BTC-USD": {
                "price": 73000.0,
                "change_pct": -2.1,
                "mtm_usd": 7300.0,
                "weight": 0.6,
            }
        }
    }
    live = live_market_data_from_analysis(result)
    assert live["BTC-USD"]["price_usd"] == 73000.0
    assert live["BTC-USD"]["change_pct_1d"] == -2.1

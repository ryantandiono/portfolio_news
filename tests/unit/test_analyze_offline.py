"""Offline tests using mocked market data."""

from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from quant_engine.pipeline import portfolio_snapshot_hash, run_analysis
from quant_engine.models import Holding, PortfolioInput


@pytest.fixture
def sample_portfolio():
    return PortfolioInput(
        holdings=[
            Holding(ticker="AAA", quantity=10, currency="USD", name="Company A"),
            Holding(ticker="BBB", quantity=5, currency="USD", name="Company B"),
        ]
    )


def test_snapshot_hash_stable(sample_portfolio):
    h1 = portfolio_snapshot_hash(sample_portfolio)
    h2 = portfolio_snapshot_hash(sample_portfolio)
    assert h1 == h2


@patch("quant_engine.pipeline.fetch_close_prices")
@patch("quant_engine.pipeline.align_close_prices")
@patch("quant_engine.pipeline.compute_mtm_and_weights")
@patch("quant_engine.pipeline.compute_risk_metrics")
@patch("quant_engine.pipeline.run_scenario_analysis")
def test_analyze_sync_path(mock_scenarios, mock_risk, mock_mtm, mock_align, mock_fetch, sample_portfolio):
    from quant_engine.models import AssetMetrics, RiskMetrics

    raw = pd.DataFrame({"AAA": [100, 101], "BBB": [50, 51]}, index=["d1", "d2"])
    mock_fetch.return_value = (raw, [], {})
    mock_align.return_value = raw
    mock_mtm.return_value = (
        1000.0,
        {
            "AAA": AssetMetrics(price=101, change_pct=1, weight=0.6, mtm_usd=600),
            "BBB": AssetMetrics(price=51, change_pct=2, weight=0.4, mtm_usd=400),
        },
    )
    mock_risk.return_value = RiskMetrics(correlation_matrix={"AAA": {"AAA": 1}}, volatility_pct=12.5)
    mock_scenarios.return_value = []

    result = run_analysis(sample_portfolio, include_monte_carlo=False, include_news=False)
    assert result.total_usd == 1000.0
    assert result.risk_metrics.volatility_pct == 12.5
    assert result.monte_carlo is None

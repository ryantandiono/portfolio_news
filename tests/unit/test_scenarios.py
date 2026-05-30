"""Scenario shock override tests."""

import pandas as pd

from quant_engine.models import AssetMetrics
from quant_engine.risk.scenarios import run_scenario_analysis


def _sample_prices() -> pd.DataFrame:
    idx = pd.date_range("2024-01-01", periods=30, freq="D")
    return pd.DataFrame(
        {
            "AAA": [100 + i * 0.5 for i in range(30)],
            "BBB": [50 + i * 0.2 for i in range(30)],
        },
        index=idx,
    )


def _sample_assets() -> dict[str, AssetMetrics]:
    return {
        "AAA": AssetMetrics(price=115, change_pct=1, weight=0.6, mtm_usd=600),
        "BBB": AssetMetrics(price=56, change_pct=1, weight=0.4, mtm_usd=400),
    }


def test_shock_override_scales_portfolio_change():
    close = _sample_prices()
    assets = _sample_assets()
    tickers = ["AAA", "BBB"]

    default_results = run_scenario_analysis(
        close, assets, tickers, scenario_ids=["us_equity_crash"]
    )
    override_results = run_scenario_analysis(
        close,
        assets,
        tickers,
        scenario_ids=["us_equity_crash"],
        shock_overrides={"us_equity_crash": -0.25},
    )

    assert len(default_results) == 1
    assert len(override_results) == 1
    base = default_results[0].portfolio_change_pct
    scaled = override_results[0].portfolio_change_pct
    assert base != 0
    ratio = scaled / base
    assert 1.2 <= ratio <= 1.3
    assert "25" in override_results[0].label


def test_list_scenario_catalog():
    from quant_engine.risk.scenarios import list_scenario_catalog

    catalog = list_scenario_catalog()
    assert len(catalog) == 4
    ids = {item["id"] for item in catalog}
    assert "us_equity_crash" in ids
    assert "tech_crash" in ids

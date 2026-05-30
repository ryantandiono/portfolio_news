"""Golden tests using fixture CSV (no live Yahoo)."""

import json
from pathlib import Path

import pandas as pd
import pytest

from quant_engine.models import Holding
from quant_engine.risk.metrics import compute_risk_metrics
from quant_engine.valuation.mtm import compute_mtm_and_weights

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
EXPECTED = json.loads((FIXTURES / "expected_mtm.json").read_text())


def test_golden_weights_and_volatility():
    df = pd.read_csv(FIXTURES / "prices_mixed.csv", index_col=0)
    df.index = df.index.astype(str)

    holdings = [
        Holding(ticker="AAA", quantity=10, currency="USD"),
        Holding(ticker="BBB", quantity=5, currency="USD"),
    ]

    total, assets = compute_mtm_and_weights(holdings, df)
    risk = compute_risk_metrics(df, assets, ["AAA", "BBB"])

    assert total == pytest.approx(EXPECTED["total_usd"], rel=1e-4)
    assert sum(a.weight for a in assets.values()) == pytest.approx(EXPECTED["weights_sum"], abs=1e-5)
    assert risk.volatility_pct >= EXPECTED["volatility_pct_min"]
    assert risk.correlation_matrix["AAA"]["AAA"] == pytest.approx(1.0, abs=0.01)

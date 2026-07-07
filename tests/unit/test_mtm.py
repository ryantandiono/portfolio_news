"""Golden-style tests for MTM and alignment (offline fixtures)."""

import pandas as pd
import pytest

from quant_engine.models import Holding
from quant_engine.valuation.mtm import (
    compute_mtm_and_weights,
    native_amount_to_usd,
    price_to_usd_per_unit,
)


class _FakeProvider:
    def fetch_fx_rate(self, pair: str) -> float | None:
        rates = {
            "IDR=X": 17738.0,
            "USDIDR=X": 17738.0,
            "EURUSD=X": 1.16,
            "USDJPY=X": 150.0,
        }
        return rates.get(pair)


def test_weights_sum_to_one():
    holdings = [
        Holding(ticker="AAA", quantity=10, currency="USD"),
        Holding(ticker="BBB", quantity=5, currency="USD"),
    ]
    close = pd.DataFrame(
        {"AAA": [100.0, 110.0], "BBB": [50.0, 50.0]},
        index=["2024-01-01", "2024-01-02"],
    )

    total, assets = compute_mtm_and_weights(holdings, close)
    assert total == pytest.approx(10 * 110 + 5 * 50, rel=1e-6)
    assert sum(a.weight for a in assets.values()) == pytest.approx(1.0, abs=1e-6)


def test_jk_lot_converts_idr_to_usd():
    """BBCA.JK: 10k IDR/share × 100 shares/lot ÷ IDR per USD."""
    usd_per_lot = price_to_usd_per_unit(
        "BBCA.JK", 10000.0, "IDR", provider=_FakeProvider(), idr_per_usd=17738.0
    )
    assert usd_per_lot == pytest.approx(1_000_000 / 17738.0, rel=1e-4)


def test_jk_ignores_wrong_currency_still_converts_from_idr_quote():
    """Listing is IDR regardless of holding currency field."""
    usd_idr = price_to_usd_per_unit(
        "BBCA.JK", 10000.0, "IDR", provider=_FakeProvider(), idr_per_usd=17738.0
    )
    usd_usd_field = price_to_usd_per_unit(
        "BBCA.JK", 10000.0, "USD", provider=_FakeProvider(), idr_per_usd=17738.0
    )
    assert usd_usd_field == pytest.approx(usd_idr, rel=1e-6)


def test_crypto_quantity_multiplies_usd_price():
    holdings = [Holding(ticker="BTC-USD", quantity=0.153, currency="USD")]
    close = pd.DataFrame({"BTC-USD": [100_000.0]}, index=["2026-01-01"])

    total, assets = compute_mtm_and_weights(holdings, close)

    assert total == pytest.approx(15_300.0, rel=1e-6)
    assert assets["BTC-USD"].mtm_usd == pytest.approx(15_300.0, rel=1e-6)


def test_bare_crypto_fetches_yahoo_usd_pair():
    from quant_engine.data.prices import fetch_close_prices

    class Provider:
        requested: list[str]

        def __init__(self) -> None:
            self.requested = []

        def fetch_history(self, ticker: str, period: str) -> pd.Series:
            self.requested.append(ticker)
            return pd.Series([100_000.0], index=["2026-01-01"])

    provider = Provider()
    close, failed, _ = fetch_close_prices(["BTC"], provider=provider, max_workers=1)

    assert provider.requested == ["BTC-USD"]
    assert failed == []
    assert close["BTC"].iloc[-1] == 100_000.0


def test_eur_multiply_usd_per_eur():
    provider = _FakeProvider()
    assert native_amount_to_usd(100.0, "EUR", provider) == pytest.approx(116.0, rel=1e-6)


def test_idr_divide_by_idr_per_usd():
    provider = _FakeProvider()
    assert native_amount_to_usd(17738.0, "IDR", provider) == pytest.approx(1.0, rel=1e-4)


def test_correlation_matrix_symmetric():
    from quant_engine.risk.metrics import compute_risk_metrics
    from quant_engine.models import AssetMetrics

    close = pd.DataFrame(
        {
            "A": [1.0, 1.1, 1.2, 1.15],
            "B": [2.0, 2.1, 2.0, 2.2],
        },
        index=["d1", "d2", "d3", "d4"],
    )
    assets = {
        "A": AssetMetrics(price=1.15, change_pct=0, weight=0.5, mtm_usd=50),
        "B": AssetMetrics(price=2.2, change_pct=0, weight=0.5, mtm_usd=50),
    }
    risk = compute_risk_metrics(close, assets, ["A", "B"])
    corr = risk.correlation_matrix
    assert corr["A"]["A"] == pytest.approx(1.0, abs=0.01)
    assert corr["A"]["B"] == pytest.approx(corr["B"]["A"], abs=0.01)

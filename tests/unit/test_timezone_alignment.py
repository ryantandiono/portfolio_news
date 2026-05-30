import pandas as pd

from quant_engine.data.prices import align_close_prices, normalize_index_to_string_dates


def test_normalize_strips_to_string_dates():
    idx = pd.to_datetime(["2024-01-01 16:00:00+00:00", "2024-01-02 21:00:00+00:00"])
    s = pd.Series([100.0, 101.0], index=idx)
    out = normalize_index_to_string_dates(s)
    assert all(isinstance(i, str) for i in out.index)
    assert "2024-01-01" in out.index[0]


def test_align_ffill_bfill_fills_gaps():
    close = pd.DataFrame(
        {
            "CRYPTO": [1.0, None, 3.0],
            "STOCK": [None, 2.0, 2.0],
        },
        index=["2024-01-01", "2024-01-02", "2024-01-03"],
    )
    aligned = align_close_prices(close)
    assert aligned.loc["2024-01-02", "CRYPTO"] == 1.0
    assert aligned.loc["2024-01-01", "STOCK"] == 2.0
    assert not aligned.isna().any().any()

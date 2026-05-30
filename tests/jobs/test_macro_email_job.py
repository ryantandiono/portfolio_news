"""Tests for send_macro_report CLI job."""

import importlib.util
import os
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

os.environ.setdefault("AUTH_DISABLED", "true")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://portfolio:portfolio@localhost:5432/portfolio_analyzer",
)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages"))
sys.path.insert(0, str(ROOT / "apps" / "api"))


def _load_job_module():
    spec = importlib.util.spec_from_file_location(
        "send_macro_report", ROOT / "jobs" / "send_macro_report.py"
    )
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.asyncio
async def test_send_macro_report_job_no_snapshots(capsys):
    send_macro_report = _load_job_module()

    mock_portfolio = MagicMock()
    mock_portfolio.id = "portfolio-id"

    mock_session = AsyncMock()
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=None)

    mock_user_result = MagicMock()
    mock_user_result.scalar_one_or_none.return_value = None
    mock_pf_result = MagicMock()
    mock_pf_result.scalar_one_or_none.return_value = mock_portfolio
    mock_session.execute = AsyncMock(side_effect=[mock_user_result, mock_pf_result])

    with (
        patch("portfolio_api.database.init_db", new_callable=AsyncMock),
        patch("portfolio_api.database.async_session", return_value=mock_session),
        patch(
            "portfolio_api.services.snapshots.get_latest_snapshot",
            new_callable=AsyncMock,
            return_value=None,
        ),
        pytest.raises(SystemExit) as exc,
    ):
        await send_macro_report.main()

    assert exc.value.code == 1
    captured = capsys.readouterr()
    assert "No saved snapshots" in captured.err


@pytest.mark.asyncio
async def test_send_macro_report_job_success(capsys):
    send_macro_report = _load_job_module()

    mock_portfolio = MagicMock()
    mock_portfolio.id = "portfolio-id"

    mock_snap = MagicMock()
    mock_snap.version = 3
    mock_snap.saved_at.strftime.return_value = "2026-05-30 07:00 UTC"
    mock_snap.distribution = {"total_usd": 5000.0, "volatility_pct": 30.0}
    mock_snap.holdings = [{"ticker": "URA", "quantity": 1, "currency": "USD"}]

    mock_session = AsyncMock()
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=None)

    mock_user_result = MagicMock()
    mock_user_result.scalar_one_or_none.return_value = MagicMock()
    mock_pf_result = MagicMock()
    mock_pf_result.scalar_one_or_none.return_value = mock_portfolio
    mock_session.execute = AsyncMock(side_effect=[mock_user_result, mock_pf_result])

    from quant_engine.models import Holding

    with (
        patch("portfolio_api.database.init_db", new_callable=AsyncMock),
        patch("portfolio_api.database.async_session", return_value=mock_session),
        patch(
            "portfolio_api.services.snapshots.get_latest_snapshot",
            new_callable=AsyncMock,
            return_value=mock_snap,
        ),
        patch(
            "portfolio_api.services.snapshots.snapshot_holdings",
            return_value=[Holding(ticker="URA", quantity=1, currency="USD")],
        ),
        patch(
            "portfolio_api.services.macro_email.send_macro_report_email",
            new_callable=AsyncMock,
            return_value="user@gmail.com",
        ) as mock_send,
    ):
        await send_macro_report.main()

    captured = capsys.readouterr()
    assert "Macro report sent to user@gmail.com" in captured.out
    assert "snapshot v3" in captured.out
    mock_send.assert_awaited_once()

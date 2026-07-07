"""Tests for send_macro_report CLI job."""

import importlib.util
import os
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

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
async def test_send_macro_report_job_no_holdings(capsys):
    send_macro_report = _load_job_module()

    mock_portfolio = MagicMock()
    mock_portfolio.id = "portfolio-id"

    mock_session = AsyncMock()
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=None)

    with (
        patch("portfolio_api.database.init_db", new_callable=AsyncMock),
        patch("portfolio_api.database.async_session", return_value=mock_session),
        patch(
            "portfolio_api.services.holdings.get_or_create_personal_portfolio",
            new_callable=AsyncMock,
            return_value=mock_portfolio,
        ),
        patch(
            "portfolio_api.services.holdings.get_live_holdings",
            new_callable=AsyncMock,
            return_value=[],
        ),
        pytest.raises(SystemExit) as exc,
    ):
        await send_macro_report.main()

    assert exc.value.code == 1
    captured = capsys.readouterr()
    assert "No holdings found" in captured.err


@pytest.mark.asyncio
async def test_send_macro_report_job_success(capsys):
    send_macro_report = _load_job_module()

    mock_portfolio = MagicMock()
    mock_portfolio.id = "portfolio-id"

    mock_session = AsyncMock()
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=None)

    from portfolio_api.models import Holding

    with (
        patch("portfolio_api.database.init_db", new_callable=AsyncMock),
        patch("portfolio_api.database.async_session", return_value=mock_session),
        patch(
            "portfolio_api.services.holdings.get_or_create_personal_portfolio",
            new_callable=AsyncMock,
            return_value=mock_portfolio,
        ),
        patch(
            "portfolio_api.services.holdings.get_live_holdings",
            new_callable=AsyncMock,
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
    assert "1 live holdings" in captured.out
    mock_send.assert_awaited_once()

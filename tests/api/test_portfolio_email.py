"""Tests for on-demand macro report email endpoint."""

import os
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("AUTH_DISABLED", "true")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://portfolio:portfolio@localhost:5432/portfolio_analyzer",
)

HOLDINGS = [{"ticker": "URA", "quantity": 1, "currency": "USD", "name": "Uranium ETF"}]


@pytest.mark.asyncio
async def test_email_macro_report_503_when_gmail_missing(api_client, monkeypatch):
    monkeypatch.setattr("portfolio_api.routers.portfolio_email.settings.gmail_address", "")
    monkeypatch.setattr("portfolio_api.routers.portfolio_email.settings.gmail_app_password", "")

    r = await api_client.post(
        "/portfolio/macro-report/email",
        json={"holdings": HOLDINGS},
    )
    assert r.status_code == 503
    assert "Gmail" in r.json()["detail"]


@pytest.mark.asyncio
async def test_email_macro_report_400_without_holdings(api_client, monkeypatch):
    monkeypatch.setattr("portfolio_api.services.macro_email.settings.gmail_address", "user@gmail.com")
    monkeypatch.setattr("portfolio_api.services.macro_email.settings.gmail_app_password", "secret")

    r = await api_client.post("/portfolio/macro-report/email", json={"holdings": []})
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_email_macro_report_success(api_client, monkeypatch):
    monkeypatch.setattr("portfolio_api.services.macro_email.settings.gmail_address", "user@gmail.com")
    monkeypatch.setattr("portfolio_api.services.macro_email.settings.gmail_app_password", "secret")
    monkeypatch.setattr("portfolio_api.services.macro_email.settings.gmail_recipient", "recipient@gmail.com")

    with (
        patch("portfolio_api.services.macro_email.fetch_portfolio_news", return_value={}),
        patch(
            "portfolio_api.services.macro_email.summarize_macro_report_html",
            return_value="<p>Briefing</p>",
        ),
        patch(
            "portfolio_api.services.macro_email.send_html_email",
            return_value="recipient@gmail.com",
        ) as mock_send,
        patch(
            "portfolio_api.services.macro_email.run_analysis",
        ) as mock_analysis,
    ):
        mock_result = MagicMock()
        mock_result.model_dump.return_value = {
            "total_usd": 1000.0,
            "risk_metrics": {"volatility_pct": 25.0},
            "assets": {"URA": {"price": 10.0, "change_pct": 1.0, "mtm_usd": 1000.0, "weight": 1.0}},
        }
        mock_analysis.return_value = mock_result
        r = await api_client.post(
            "/portfolio/macro-report/email",
            json={"holdings": HOLDINGS},
        )

    assert r.status_code == 200
    body = r.json()
    assert body["sent"] is True
    assert body["recipient"] == "recipient@gmail.com"
    mock_send.assert_called_once()

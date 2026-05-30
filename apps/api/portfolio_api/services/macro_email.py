"""Shared macro report email pipeline (Gmail + Qwen briefing)."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from html import escape

from portfolio_api.config import settings
from quant_engine import run_analysis
from quant_engine.email.gmail import send_html_email
from quant_engine.models import Holding, PortfolioInput
from quant_engine.news.fetch import fetch_portfolio_news
from quant_engine.news.summarize import summarize_macro_report_html


def live_market_data_from_analysis(result: dict) -> dict[str, dict]:
    """Per-ticker spot metrics from run_analysis (Yahoo Finance)."""
    assets = result.get("assets") or {}
    out: dict[str, dict] = {}
    for ticker, metrics in assets.items():
        if not isinstance(metrics, dict):
            continue
        out[ticker] = {
            "price_usd": metrics.get("price"),
            "change_pct_1d": metrics.get("change_pct"),
            "mtm_usd": metrics.get("mtm_usd"),
            "weight": metrics.get("weight"),
        }
    return out


def wrap_email_html(
    *,
    date_label: str,
    total_usd: float | None,
    volatility_pct: float | None,
    holdings: list[Holding],
    live_market_data: dict[str, dict],
    ai_html: str,
) -> str:
    rows = "".join(
        f"<tr><td>{escape(h.ticker)}</td><td>{h.quantity}</td>"
        f"<td>{escape(h.currency)}</td><td>{escape(h.name or '—')}</td></tr>"
        for h in holdings
    )
    total_str = f"${total_usd:,.2f}" if total_usd is not None else "—"
    vol_str = f"{volatility_pct}%" if volatility_pct is not None else "—"
    spot_rows = ""
    for h in holdings:
        m = live_market_data.get(h.ticker) or {}
        price = m.get("price_usd")
        chg = m.get("change_pct_1d")
        if price is None:
            continue
        chg_str = f"{chg:+.2f}%" if chg is not None else "—"
        spot_rows += (
            f"<tr><td><strong>{escape(h.ticker)} spot (live)</strong></td>"
            f"<td>${price:,.2f} ({chg_str} 1d)</td></tr>"
        )

    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><title>Portfolio Macro Briefing</title></head>
<body style="font-family: Georgia, serif; color: #1a1a1a; max-width: 720px; margin: 0 auto; padding: 24px;">
  <h1 style="font-size: 22px; border-bottom: 2px solid #333; padding-bottom: 8px;">
    Portfolio Macro Briefing
  </h1>
  <p style="color: #555;">{escape(date_label)}</p>
  <table style="margin: 16px 0; border-collapse: collapse; width: 100%;">
    <tr><td><strong>Total value (USD)</strong></td><td>{total_str}</td></tr>
    <tr><td><strong>Annualized volatility</strong></td><td>{vol_str}</td></tr>
    {spot_rows}
  </table>
  <h2 style="font-size: 16px;">Holdings</h2>
  <table style="border-collapse: collapse; width: 100%; font-size: 14px;">
    <thead>
      <tr style="background: #f4f4f4;">
        <th style="text-align: left; padding: 6px;">Ticker</th>
        <th style="text-align: right; padding: 6px;">Qty</th>
        <th style="text-align: left; padding: 6px;">Currency</th>
        <th style="text-align: left; padding: 6px;">News query</th>
      </tr>
    </thead>
    <tbody>{rows}</tbody>
  </table>
  <hr style="margin: 24px 0; border: none; border-top: 1px solid #ddd;" />
  {ai_html}
</body>
</html>"""


async def send_macro_report_email(
    holdings: list[Holding],
    *,
    saved_distribution: dict | None = None,
) -> str:
    """Build and send macro briefing email. Returns recipient address."""
    if not settings.gmail_address or not settings.gmail_app_password:
        raise RuntimeError(
            "Gmail not configured. Set GMAIL_ADDRESS and GMAIL_APP_PASSWORD in .env"
        )
    if not holdings:
        raise ValueError("holdings required")

    report_as_of = datetime.now(timezone.utc).isoformat()
    holdings_snapshot = list(holdings)

    def _analyze_holdings() -> dict:
        return run_analysis(
            PortfolioInput(holdings=holdings_snapshot),
            include_monte_carlo=False,
            include_scenarios=False,
        ).model_dump()

    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, _analyze_holdings)
    live_market_data = live_market_data_from_analysis(result)

    if saved_distribution:
        total_usd = saved_distribution.get("total_usd")
        volatility_pct = saved_distribution.get("volatility_pct")
    else:
        total_usd = result.get("total_usd")
        volatility_pct = result.get("risk_metrics", {}).get("volatility_pct")

    def _run() -> str:
        raw = fetch_portfolio_news(holdings)
        benchmark = settings.benchmark_volatility_pct
        vol_ratio: float | None = None
        if volatility_pct is not None and benchmark > 0:
            vol_ratio = round(float(volatility_pct) / benchmark, 2)
        portfolio_context = {
            "total_usd": total_usd,
            "volatility_pct": volatility_pct,
            "benchmark_volatility_pct": benchmark,
            "volatility_vs_benchmark_ratio": vol_ratio,
            "holdings": [h.model_dump() for h in holdings],
            "tickers": [h.ticker for h in holdings],
            "live_market_data": live_market_data,
            "report_as_of_utc": report_as_of,
        }
        ai_html = summarize_macro_report_html(
            raw,
            portfolio_context,
            api_key=settings.qwen_api_key or None,
            base_url=settings.qwen_base_url or None,
            model=settings.qwen_model or None,
        )
        date_label = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        html = wrap_email_html(
            date_label=date_label,
            total_usd=total_usd,
            volatility_pct=volatility_pct,
            holdings=holdings,
            live_market_data=live_market_data,
            ai_html=ai_html,
        )
        subject = f"Portfolio Macro Briefing | {datetime.now(timezone.utc).strftime('%Y-%m-%d')}"
        return send_html_email(
            subject,
            html,
            address=settings.gmail_address or None,
            app_password=settings.gmail_app_password or None,
            recipient=settings.gmail_recipient or None,
        )

    return await asyncio.to_thread(_run)

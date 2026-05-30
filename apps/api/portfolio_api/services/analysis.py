"""Run quant_engine analysis and persist results."""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from portfolio_api.models import AnalysisRun, AnalysisStatus, Holding as DbHolding, Portfolio, SubscriptionTier, User
from quant_engine import run_analysis
from quant_engine.pipeline import portfolio_snapshot_hash
from quant_engine.models import Holding as QHolding, PortfolioInput

logger = logging.getLogger(__name__)


def portfolio_input_from_db(portfolio: Portfolio) -> PortfolioInput:
    return PortfolioInput(
        holdings=[
            QHolding(
                ticker=h.ticker,
                quantity=h.quantity,
                currency=h.currency,
                name=h.display_name,
                type=h.asset_type,
            )
            for h in portfolio.holdings
        ]
    )


async def run_analysis_sync(
    portfolio: Portfolio,
    *,
    include_monte_carlo: bool,
    include_news: bool = False,
    include_sentiment: bool = False,
    scenario_ids: list[str] | None = None,
    shock_overrides: dict[str, float] | None = None,
    db: AsyncSession | None = None,
) -> dict:
    inp = portfolio_input_from_db(portfolio)
    tickers = [h.ticker.strip() for h in inp.holdings if h.ticker.strip()]

    loop = asyncio.get_event_loop()

    async def _cache_prices(period: str, ttl: int) -> dict[str, dict]:
        if db is None:
            return {}
        from portfolio_api.services.cache import get_cached_prices

        out: dict[str, dict] = {}
        for t in tickers:
            row = await get_cached_prices(db, t, period, max_age_minutes=ttl)
            if row and "series" in row:
                out[t] = row
        return out

    risk_cache = await _cache_prices("60d", 15)
    long_cache = await _cache_prices("5y", 24 * 60) if include_monte_carlo else {}

    def _run():
        return run_analysis(
            inp,
            include_monte_carlo=include_monte_carlo,
            include_scenarios=True,
            include_news=include_news,
            include_sentiment=include_sentiment,
            scenario_ids=scenario_ids,
            shock_overrides=shock_overrides,
            cached_close_60d=risk_cache or None,
            cached_close_5y=long_cache or None,
        )

    result = await loop.run_in_executor(None, _run)

    if db is not None:
        from portfolio_api.models import PriceCache

        meta = result.metadata or {}
        for period, key in [("60d", "cached_series_60d"), ("5y", "cached_series_5y")]:
            series_map = meta.get(key) or {}
            for ticker, entry in series_map.items():
                if not entry:
                    continue
                payload = entry if isinstance(entry, dict) and "series" in entry else {"series": entry}
                db.add(PriceCache(ticker=ticker, period=period, payload=payload))
        await db.commit()

    return result.model_dump()


async def find_cached_analysis(
    db: AsyncSession,
    portfolio_id: uuid.UUID,
    snapshot_hash: str,
    include_monte_carlo: bool,
) -> AnalysisRun | None:
    result = await db.execute(
        select(AnalysisRun)
        .where(
            AnalysisRun.portfolio_id == portfolio_id,
            AnalysisRun.snapshot_hash == snapshot_hash,
            AnalysisRun.status == AnalysisStatus.completed,
            AnalysisRun.include_monte_carlo == include_monte_carlo,
        )
        .order_by(AnalysisRun.completed_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def execute_analysis_job(db: AsyncSession, run_id: uuid.UUID) -> None:
    result = await db.execute(select(AnalysisRun).where(AnalysisRun.id == run_id))
    run = result.scalar_one_or_none()
    if not run:
        return

    pf_result = await db.execute(
        select(Portfolio).where(Portfolio.id == run.portfolio_id)
    )
    portfolio = pf_result.scalar_one()
    await db.refresh(portfolio, ["holdings"])

    run.status = AnalysisStatus.running
    await db.commit()

    try:
        payload = await run_analysis_sync(
            portfolio,
            include_monte_carlo=run.include_monte_carlo,
            db=db,
        )
        run.result = payload
        run.status = AnalysisStatus.completed
        run.completed_at = datetime.now(timezone.utc)
    except Exception as exc:
        logger.exception("Analysis job failed: %s", run_id)
        run.status = AnalysisStatus.failed
        run.error_message = str(exc)
        run.completed_at = datetime.now(timezone.utc)

    await db.commit()

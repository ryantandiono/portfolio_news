from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from portfolio_api.auth import get_current_user, verify_portfolio_owner
from portfolio_api.database import get_db
from portfolio_api.deps import verify_app_password
from portfolio_api.models import (
    AnalysisRun,
    AnalysisStatus,
    Holding,
    Portfolio,
    PortfolioSnapshot,
    SubscriptionTier,
    User,
)
from portfolio_api.schemas import ScenarioOptions
from portfolio_api.services.analysis import (
    find_cached_analysis,
    portfolio_input_from_db,
    run_analysis_sync,
)
from portfolio_api.services.entitlements import check_and_increment_usage, require_monte_carlo_access
from portfolio_api.services.jobs import enqueue_analysis
from quant_engine.pipeline import portfolio_snapshot_hash

router = APIRouter(
    prefix="/portfolios",
    tags=["portfolios"],
    dependencies=[Depends(verify_app_password)],
)


class HoldingCreate(BaseModel):
    ticker: str
    quantity: float
    currency: str = "USD"
    name: str | None = None
    type: str | None = None


class DistributionSnapshot(BaseModel):
    total_usd: float
    volatility_pct: float | None = None
    assets: dict[str, dict] = Field(default_factory=dict)


class PortfolioCreate(BaseModel):
    name: str = "My Portfolio"
    holdings: list[HoldingCreate] = Field(default_factory=list)
    distribution: DistributionSnapshot | None = None


class SnapshotListItem(BaseModel):
    id: uuid.UUID
    version: int
    saved_at: datetime
    name: str
    holding_count: int
    holdings: list[HoldingCreate] = Field(default_factory=list)
    distribution: DistributionSnapshot | None = None

    model_config = {"from_attributes": True}


class SnapshotDetail(BaseModel):
    id: uuid.UUID
    version: int
    saved_at: datetime
    name: str
    holdings: list[HoldingCreate]
    distribution: DistributionSnapshot | None = None


class PortfolioResponse(BaseModel):
    id: uuid.UUID
    name: str
    holdings: list[HoldingCreate]

    model_config = {"from_attributes": True}


@router.post("", response_model=PortfolioResponse)
async def create_portfolio(
    body: PortfolioCreate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    portfolio = Portfolio(user_id=user.id, name=body.name)
    db.add(portfolio)
    await db.flush()
    for h in body.holdings:
        db.add(
            Holding(
                portfolio_id=portfolio.id,
                ticker=h.ticker.strip().upper(),
                quantity=h.quantity,
                currency=h.currency,
                display_name=h.name,
                asset_type=h.type,
            )
        )
    await db.commit()
    await db.refresh(portfolio, ["holdings"])
    return PortfolioResponse(
        id=portfolio.id,
        name=portfolio.name,
        holdings=[
            HoldingCreate(
                ticker=x.ticker,
                quantity=x.quantity,
                currency=x.currency,
                name=x.display_name,
                type=x.asset_type,
            )
            for x in portfolio.holdings
        ],
    )


@router.get("", response_model=list[PortfolioResponse])
async def list_portfolios(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(Portfolio)
        .where(Portfolio.user_id == user.id)
        .options(selectinload(Portfolio.holdings))
    )
    portfolios = result.scalars().all()
    return [
        PortfolioResponse(
            id=p.id,
            name=p.name,
            holdings=[
                HoldingCreate(
                    ticker=h.ticker,
                    quantity=h.quantity,
                    currency=h.currency,
                    name=h.display_name,
                    type=h.asset_type,
                )
                for h in p.holdings
            ],
        )
        for p in portfolios
    ]


@router.get("/{portfolio_id}", response_model=PortfolioResponse)
async def get_portfolio(
    portfolio_id: uuid.UUID,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    portfolio = await verify_portfolio_owner(portfolio_id, user, db)
    await db.refresh(portfolio, ["holdings"])
    return PortfolioResponse(
        id=portfolio.id,
        name=portfolio.name,
        holdings=[
            HoldingCreate(
                ticker=h.ticker,
                quantity=h.quantity,
                currency=h.currency,
                name=h.display_name,
                type=h.asset_type,
            )
            for h in portfolio.holdings
        ],
    )


def _portfolio_response(portfolio: Portfolio) -> PortfolioResponse:
    return PortfolioResponse(
        id=portfolio.id,
        name=portfolio.name,
        holdings=[
            HoldingCreate(
                ticker=h.ticker,
                quantity=h.quantity,
                currency=h.currency,
                name=h.display_name,
                type=h.asset_type,
            )
            for h in portfolio.holdings
        ],
    )


def _holdings_to_json(holdings: list[HoldingCreate]) -> list[dict[str, Any]]:
    return [
        {
            "ticker": h.ticker.strip().upper(),
            "quantity": h.quantity,
            "currency": h.currency,
            "name": h.name,
            "type": h.type,
        }
        for h in holdings
    ]


def _holdings_from_json(data: list[dict]) -> list[HoldingCreate]:
    return [
        HoldingCreate(
            ticker=item["ticker"],
            quantity=item["quantity"],
            currency=item.get("currency", "USD"),
            name=item.get("name"),
            type=item.get("type"),
        )
        for item in data
    ]


async def _insert_snapshot(
    db: AsyncSession,
    portfolio: Portfolio,
    holdings: list[HoldingCreate],
    distribution: DistributionSnapshot | None,
) -> None:
    result = await db.execute(
        select(func.coalesce(func.max(PortfolioSnapshot.version), 0)).where(
            PortfolioSnapshot.portfolio_id == portfolio.id
        )
    )
    next_version = int(result.scalar_one()) + 1
    dist_payload = distribution.model_dump() if distribution else None
    db.add(
        PortfolioSnapshot(
            portfolio_id=portfolio.id,
            version=next_version,
            name=portfolio.name,
            holdings=_holdings_to_json(holdings),
            distribution=dist_payload,
        )
    )


async def _replace_holdings(db: AsyncSession, portfolio_id: uuid.UUID, holdings: list[HoldingCreate]) -> None:
    await db.execute(delete(Holding).where(Holding.portfolio_id == portfolio_id))
    for h in holdings:
        db.add(
            Holding(
                portfolio_id=portfolio_id,
                ticker=h.ticker.strip().upper(),
                quantity=h.quantity,
                currency=h.currency,
                display_name=h.name,
                asset_type=h.type,
            )
        )


@router.put("/{portfolio_id}", response_model=PortfolioResponse)
async def update_portfolio(
    portfolio_id: uuid.UUID,
    body: PortfolioCreate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    create_snapshot: bool = False,
):
    portfolio = await verify_portfolio_owner(portfolio_id, user, db)
    portfolio.name = body.name
    await _replace_holdings(db, portfolio.id, body.holdings)
    if create_snapshot:
        await _insert_snapshot(db, portfolio, body.holdings, body.distribution)
    await db.commit()
    await db.refresh(portfolio, ["holdings"])
    return _portfolio_response(portfolio)


@router.get("/{portfolio_id}/snapshots", response_model=list[SnapshotListItem])
async def list_portfolio_snapshots(
    portfolio_id: uuid.UUID,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    await verify_portfolio_owner(portfolio_id, user, db)
    result = await db.execute(
        select(PortfolioSnapshot)
        .where(PortfolioSnapshot.portfolio_id == portfolio_id)
        .order_by(PortfolioSnapshot.version.desc())
    )
    rows = result.scalars().all()
    return [
        SnapshotListItem(
            id=s.id,
            version=s.version,
            saved_at=s.saved_at,
            name=s.name,
            holding_count=len(s.holdings) if isinstance(s.holdings, list) else 0,
            holdings=_holdings_from_json(s.holdings) if isinstance(s.holdings, list) else [],
            distribution=DistributionSnapshot(**s.distribution) if s.distribution else None,
        )
        for s in rows
    ]


@router.get("/{portfolio_id}/snapshots/{snapshot_id}", response_model=SnapshotDetail)
async def get_portfolio_snapshot(
    portfolio_id: uuid.UUID,
    snapshot_id: uuid.UUID,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    await verify_portfolio_owner(portfolio_id, user, db)
    result = await db.execute(
        select(PortfolioSnapshot).where(
            PortfolioSnapshot.id == snapshot_id,
            PortfolioSnapshot.portfolio_id == portfolio_id,
        )
    )
    snap = result.scalar_one_or_none()
    if not snap:
        raise HTTPException(status_code=404, detail="Snapshot not found")

    dist = None
    if snap.distribution:
        dist = DistributionSnapshot(**snap.distribution)

    return SnapshotDetail(
        id=snap.id,
        version=snap.version,
        saved_at=snap.saved_at,
        name=snap.name,
        holdings=_holdings_from_json(snap.holdings),
        distribution=dist,
    )


@router.delete("/{portfolio_id}/snapshots/{snapshot_id}", status_code=204)
async def delete_portfolio_snapshot(
    portfolio_id: uuid.UUID,
    snapshot_id: uuid.UUID,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    await verify_portfolio_owner(portfolio_id, user, db)
    result = await db.execute(
        select(PortfolioSnapshot).where(
            PortfolioSnapshot.id == snapshot_id,
            PortfolioSnapshot.portfolio_id == portfolio_id,
        )
    )
    snap = result.scalar_one_or_none()
    if not snap:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    await db.delete(snap)
    await db.commit()
    return None


@router.delete("/{portfolio_id}", status_code=204)
async def delete_portfolio(
    portfolio_id: uuid.UUID,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    portfolio = await verify_portfolio_owner(portfolio_id, user, db)
    await db.delete(portfolio)
    await db.commit()
    return None


class AnalyzeOptions(BaseModel):
    monte_carlo: bool = False
    async_job: bool = False
    scenario_options: ScenarioOptions | None = None


@router.post("/{portfolio_id}/analyze")
async def analyze_portfolio(
    portfolio_id: uuid.UUID,
    options: AnalyzeOptions,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    portfolio = await verify_portfolio_owner(portfolio_id, user, db)
    await db.refresh(portfolio, ["holdings"])
    if not portfolio.holdings:
        raise HTTPException(status_code=400, detail="Portfolio has no holdings")

    include_mc = options.monte_carlo
    if include_mc:
        require_monte_carlo_access(user)

    await check_and_increment_usage(db, user)

    inp = portfolio_input_from_db(portfolio)
    snap = portfolio_snapshot_hash(inp)

    cached = await find_cached_analysis(db, portfolio_id, snap, include_mc)
    if cached and cached.result:
        return {"status": "completed", "analysis_id": str(cached.id), "result": cached.result, "cached": True}

    if options.async_job or include_mc:
        run = AnalysisRun(
            portfolio_id=portfolio.id,
            user_id=user.id,
            tier=user.tier,
            status=AnalysisStatus.pending,
            snapshot_hash=snap,
            include_monte_carlo=include_mc,
        )
        db.add(run)
        await db.commit()
        await db.refresh(run)
        enqueue_analysis(run.id)
        return JSONResponse(
            status_code=202,
            content={"status": "pending", "analysis_id": str(run.id)},
        )

    opts = options.scenario_options
    scenario_ids = opts.scenario_ids if opts and opts.scenario_ids else None
    shock_overrides = opts.shock_overrides if opts and opts.shock_overrides else None

    try:
        result = await run_analysis_sync(
            portfolio,
            include_monte_carlo=False,
            db=db,
            scenario_ids=scenario_ids,
            shock_overrides=shock_overrides,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    run = AnalysisRun(
        portfolio_id=portfolio.id,
        user_id=user.id,
        tier=user.tier,
        status=AnalysisStatus.completed,
        snapshot_hash=snap,
        include_monte_carlo=False,
        result=result,
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)
    return {"status": "completed", "analysis_id": str(run.id), "result": result, "cached": False}

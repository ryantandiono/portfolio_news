"""Portfolio snapshot query helpers."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from portfolio_api.models import PortfolioSnapshot
from quant_engine.models import Holding


async def get_latest_snapshot(
    db: AsyncSession, portfolio_id: uuid.UUID
) -> PortfolioSnapshot | None:
    result = await db.execute(
        select(PortfolioSnapshot)
        .where(PortfolioSnapshot.portfolio_id == portfolio_id)
        .order_by(PortfolioSnapshot.version.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


def snapshot_holdings(snap: PortfolioSnapshot) -> list[Holding]:
    data = snap.holdings if isinstance(snap.holdings, list) else []
    return [
        Holding(
            ticker=item["ticker"],
            quantity=item["quantity"],
            currency=item.get("currency", "USD"),
            name=item.get("name"),
            type=item.get("type"),
        )
        for item in data
    ]

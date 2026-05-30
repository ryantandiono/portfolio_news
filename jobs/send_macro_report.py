#!/usr/bin/env python3
"""Send macro report email from the latest saved portfolio snapshot."""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path

_BOOT = Path(__file__).resolve().parent / "_bootstrap.py"
_spec = importlib.util.spec_from_file_location("job_bootstrap", _BOOT)
assert _spec and _spec.loader
_bootstrap = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_bootstrap)
ROOT = _bootstrap.ROOT

from dotenv import load_dotenv
from sqlalchemy import select
from sqlalchemy.orm import selectinload

load_dotenv(ROOT / ".env")


async def main() -> None:
    from portfolio_api.database import async_session, init_db
    from portfolio_api.models import Portfolio, User
    from portfolio_api.services.macro_email import send_macro_report_email
    from portfolio_api.services.snapshots import get_latest_snapshot, snapshot_holdings

    await init_db()

    async with async_session() as db:
        user_result = await db.execute(select(User).where(User.clerk_id == "dev-user").limit(1))
        user = user_result.scalar_one_or_none()

        if user:
            pf_result = await db.execute(
                select(Portfolio)
                .where(Portfolio.user_id == user.id)
                .options(selectinload(Portfolio.holdings))
                .limit(1)
            )
            portfolio = pf_result.scalar_one_or_none()
        else:
            pf_result = await db.execute(
                select(Portfolio).options(selectinload(Portfolio.holdings)).limit(1)
            )
            portfolio = pf_result.scalar_one_or_none()

        if not portfolio:
            print("No portfolio found. Save holdings on the dashboard first.", file=sys.stderr)
            raise SystemExit(1)

        snap = await get_latest_snapshot(db, portfolio.id)
        if not snap:
            print(
                "No saved snapshots. Open the dashboard and click Save portfolio first.",
                file=sys.stderr,
            )
            raise SystemExit(1)

        holdings = snapshot_holdings(snap)
        if not holdings:
            print("Latest snapshot has no holdings.", file=sys.stderr)
            raise SystemExit(1)

        distribution = snap.distribution if isinstance(snap.distribution, dict) else None
        recipient = await send_macro_report_email(holdings, saved_distribution=distribution)
        saved_label = snap.saved_at.strftime("%Y-%m-%d %H:%M UTC")
        print(f"Macro report sent to {recipient} (snapshot v{snap.version}, saved {saved_label})")


if __name__ == "__main__":
    asyncio.run(main())

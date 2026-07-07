#!/usr/bin/env python3
"""Send macro report email from the current live portfolio holdings."""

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

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")


async def main() -> None:
    from portfolio_api.database import async_session, init_db
    from portfolio_api.services.holdings import (
        get_live_holdings,
        get_or_create_personal_portfolio,
        holdings_to_quant,
    )
    from portfolio_api.services.macro_email import send_macro_report_email

    await init_db()

    async with async_session() as db:
        portfolio = await get_or_create_personal_portfolio(db)
        holdings = holdings_to_quant(await get_live_holdings(db, portfolio.id))
        if not holdings:
            print("No holdings found. Use the Telegram bot /set or /buy command first.", file=sys.stderr)
            raise SystemExit(1)

        recipient = await send_macro_report_email(holdings)
        print(f"Macro report sent to {recipient} ({len(holdings)} live holdings)")


if __name__ == "__main__":
    asyncio.run(main())

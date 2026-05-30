"""On-demand portfolio macro report email."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from portfolio_api.auth import get_current_user, verify_portfolio_owner
from portfolio_api.config import settings
from portfolio_api.database import get_db
from portfolio_api.deps import verify_app_password
from portfolio_api.models import User
from portfolio_api.services.analysis import portfolio_input_from_db
from portfolio_api.services.macro_email import send_macro_report_email
from quant_engine.models import Holding

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


class MacroReportEmailRequest(BaseModel):
    holdings: list[Holding] = Field(default_factory=list)
    portfolio_id: uuid.UUID | None = None


class MacroReportEmailResponse(BaseModel):
    sent: bool
    recipient: str


@router.post("/macro-report/email", response_model=MacroReportEmailResponse)
async def email_macro_report(
    body: MacroReportEmailRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    _pw: Annotated[None, Depends(verify_app_password)],
):
    if not settings.gmail_address or not settings.gmail_app_password:
        raise HTTPException(
            status_code=503,
            detail="Gmail not configured. Set GMAIL_ADDRESS and GMAIL_APP_PASSWORD in .env",
        )

    holdings = body.holdings

    if body.portfolio_id:
        portfolio = await verify_portfolio_owner(body.portfolio_id, user, db)
        await db.refresh(portfolio, ["holdings"])
        if not portfolio.holdings:
            raise HTTPException(status_code=400, detail="Portfolio has no holdings")
        inp = portfolio_input_from_db(portfolio)
        holdings = inp.holdings
    elif not holdings:
        raise HTTPException(status_code=400, detail="holdings or portfolio_id required")

    try:
        recipient = await send_macro_report_email(holdings)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return MacroReportEmailResponse(sent=True, recipient=recipient)

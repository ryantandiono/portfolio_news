"""Stateless analyze endpoint for MVP demos without persisted portfolio."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from portfolio_api.auth import get_current_user
from portfolio_api.models import User
from portfolio_api.schemas import ScenarioOptions
from portfolio_api.services.entitlements import require_monte_carlo_access
from quant_engine import run_analysis
from quant_engine.models import Holding, PortfolioInput

router = APIRouter(prefix="/analyze", tags=["analyze"])


class QuickAnalyzeRequest(BaseModel):
    holdings: list[Holding] = Field(default_factory=list)
    monte_carlo: bool = False
    scenario_options: ScenarioOptions | None = None


@router.post("")
async def quick_analyze(
    body: QuickAnalyzeRequest,
    user: Annotated[User, Depends(get_current_user)],
):
    if body.monte_carlo:
        require_monte_carlo_access(user)
    if not body.holdings:
        raise HTTPException(status_code=400, detail="holdings required")

    opts = body.scenario_options
    scenario_ids = opts.scenario_ids if opts and opts.scenario_ids else None
    shock_overrides = opts.shock_overrides if opts and opts.shock_overrides else None

    try:
        result = run_analysis(
            PortfolioInput(holdings=body.holdings),
            include_monte_carlo=body.monte_carlo,
            include_scenarios=True,
            scenario_ids=scenario_ids,
            shock_overrides=shock_overrides,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return result.model_dump()

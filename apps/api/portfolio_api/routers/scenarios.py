"""Scenario catalog for optional API clients."""

from fastapi import APIRouter

from quant_engine.risk.scenarios import list_scenario_catalog

router = APIRouter(prefix="/scenarios", tags=["scenarios"])


@router.get("")
async def get_scenario_catalog():
    return list_scenario_catalog()

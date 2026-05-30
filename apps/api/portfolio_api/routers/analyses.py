import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from portfolio_api.auth import get_current_user
from portfolio_api.database import get_db
from portfolio_api.models import AnalysisRun, User

router = APIRouter(prefix="/analyses", tags=["analyses"])


@router.get("/{analysis_id}")
async def get_analysis(
    analysis_id: uuid.UUID,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(AnalysisRun).where(
            AnalysisRun.id == analysis_id,
            AnalysisRun.user_id == user.id,
        )
    )
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Analysis not found")

    return {
        "id": str(run.id),
        "status": run.status.value,
        "portfolio_id": str(run.portfolio_id),
        "include_monte_carlo": run.include_monte_carlo,
        "result": run.result,
        "error_message": run.error_message,
        "created_at": run.created_at.isoformat() if run.created_at else None,
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
    }

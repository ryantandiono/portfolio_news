"""Background job dispatch (in-process + optional Redis)."""

from __future__ import annotations

import asyncio
import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from portfolio_api.database import async_session
from portfolio_api.services.analysis import execute_analysis_job

logger = logging.getLogger(__name__)


def enqueue_analysis(run_id: uuid.UUID) -> None:
    asyncio.create_task(_run_job(run_id))


async def _run_job(run_id: uuid.UUID) -> None:
    async with async_session() as db:
        try:
            await execute_analysis_job(db, run_id)
        except Exception:
            logger.exception("Background analysis job failed for run_id=%s", run_id)

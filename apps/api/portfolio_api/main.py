import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path

# Ensure packages/ and apps/api (portfolio_api package) are on path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "packages"))
sys.path.insert(0, str(ROOT / "apps" / "api"))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from portfolio_api.config import settings
from portfolio_api.database import init_db
from portfolio_api.logging_config import configure_json_logging
from portfolio_api.routers import (
    analyses,
    analyze_quick,
    billing,
    health,
    portfolio_email,
    portfolios,
    scenarios,
    symbols,
)

configure_json_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Portfolio Analyzer API", version="0.1.0", lifespan=lifespan)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(portfolios.router)
app.include_router(analyses.router)
app.include_router(analyze_quick.router)
app.include_router(billing.router)
app.include_router(symbols.router)
app.include_router(scenarios.router)
app.include_router(portfolio_email.router)

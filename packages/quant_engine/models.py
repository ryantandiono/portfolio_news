from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class Holding(BaseModel):
    ticker: str
    quantity: float
    currency: str = "USD"
    name: str | None = None
    type: str | None = None


class PortfolioInput(BaseModel):
    holdings: list[Holding]
    base_currency: str = "USD"


class AssetMetrics(BaseModel):
    price: float
    change_pct: float
    weight: float
    mtm_usd: float


class RiskMetrics(BaseModel):
    correlation_matrix: dict[str, dict[str, float]]
    covariance_matrix: dict[str, dict[str, float]] = Field(default_factory=dict)
    volatility_pct: float


class MonteCarloPath(BaseModel):
    years: list[int]
    p10: list[float]
    p50: list[float]
    p90: list[float]


class ScenarioResult(BaseModel):
    scenario_id: str
    label: str
    portfolio_change_pct: float
    asset_changes_pct: dict[str, float]


class NewsArticle(BaseModel):
    title: str
    description: str
    published_date: str
    url: str


class AnalysisResult(BaseModel):
    total_usd: float
    assets: dict[str, AssetMetrics]
    risk_metrics: RiskMetrics
    monte_carlo: MonteCarloPath | None = None
    scenarios: list[ScenarioResult] = Field(default_factory=list)
    raw_news: dict[str, list[NewsArticle]] = Field(default_factory=dict)
    news_sentiment_html: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

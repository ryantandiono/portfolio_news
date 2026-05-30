import os

import pytest

os.environ.setdefault("AUTH_DISABLED", "true")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://portfolio:portfolio@localhost:5432/portfolio_analyzer",
)


@pytest.mark.asyncio
async def test_health(api_client):
    r = await api_client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_analyze_quick(api_client):
    r = await api_client.post(
        "/analyze",
        json={
            "holdings": [{"ticker": "URA", "quantity": 1, "currency": "USD", "name": "URA"}],
            "monte_carlo": False,
        },
    )
    assert r.status_code == 200
    assert "total_usd" in r.json()


@pytest.mark.asyncio
async def test_portfolio_crud_and_analyze(api_client):
    create = await api_client.post(
        "/portfolios",
        json={
            "name": "Test",
            "holdings": [{"ticker": "URA", "quantity": 2, "currency": "USD"}],
        },
    )
    assert create.status_code == 200
    pid = create.json()["id"]

    analyze = await api_client.post(
        f"/portfolios/{pid}/analyze",
        json={"monte_carlo": False, "async_job": False},
    )
    assert analyze.status_code == 200
    body = analyze.json()
    assert body["status"] == "completed"
    assert "result" in body

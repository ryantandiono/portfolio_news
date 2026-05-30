"""Snapshot retention tests for PUT /portfolios/{id}."""

import os

import pytest

os.environ.setdefault("AUTH_DISABLED", "true")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://portfolio:portfolio@localhost:5432/portfolio_analyzer",
)


@pytest.mark.asyncio
async def test_put_without_create_snapshot_does_not_add_history(api_client):
    create = await api_client.post(
        "/portfolios",
        json={
            "name": "Snap Test",
            "holdings": [{"ticker": "URA", "quantity": 1, "currency": "USD"}],
        },
    )
    assert create.status_code == 200
    pid = create.json()["id"]

    snap_before = await api_client.get(f"/portfolios/{pid}/snapshots")
    assert snap_before.status_code == 200
    count_before = len(snap_before.json())

    update = await api_client.put(
        f"/portfolios/{pid}?create_snapshot=false",
        json={
            "name": "Snap Test",
            "holdings": [{"ticker": "URA", "quantity": 2, "currency": "USD"}],
        },
    )
    assert update.status_code == 200

    snap_after = await api_client.get(f"/portfolios/{pid}/snapshots")
    assert snap_after.status_code == 200
    assert len(snap_after.json()) == count_before


@pytest.mark.asyncio
async def test_put_with_create_snapshot_adds_history(api_client):
    create = await api_client.post(
        "/portfolios",
        json={
            "name": "Snap Save",
            "holdings": [{"ticker": "BTC-USD", "quantity": 0.1, "currency": "USD"}],
        },
    )
    assert create.status_code == 200
    pid = create.json()["id"]

    snap_before = await api_client.get(f"/portfolios/{pid}/snapshots")
    count_before = len(snap_before.json())

    update = await api_client.put(
        f"/portfolios/{pid}?create_snapshot=true",
        json={
            "name": "Snap Save",
            "holdings": [{"ticker": "BTC-USD", "quantity": 0.2, "currency": "USD"}],
            "distribution": {
                "total_usd": 10000.0,
                "volatility_pct": 42.5,
                "assets": {"BTC-USD": {"weight": 1.0, "mtm_usd": 10000.0}},
            },
        },
    )
    assert update.status_code == 200

    snap_after = await api_client.get(f"/portfolios/{pid}/snapshots")
    assert len(snap_after.json()) == count_before + 1
    latest = snap_after.json()[0]
    assert latest["holding_count"] == 1
    assert len(latest["holdings"]) == 1
    assert latest["distribution"]["volatility_pct"] == 42.5


@pytest.mark.asyncio
async def test_delete_portfolio_snapshot(api_client):
    create = await api_client.post(
        "/portfolios",
        json={
            "name": "Delete Snap",
            "holdings": [{"ticker": "URA", "quantity": 1, "currency": "USD"}],
        },
    )
    assert create.status_code == 200
    pid = create.json()["id"]

    update = await api_client.put(
        f"/portfolios/{pid}?create_snapshot=true",
        json={
            "name": "Delete Snap",
            "holdings": [{"ticker": "URA", "quantity": 1, "currency": "USD"}],
        },
    )
    assert update.status_code == 200

    snap_list = await api_client.get(f"/portfolios/{pid}/snapshots")
    assert snap_list.status_code == 200
    snapshots = snap_list.json()
    assert len(snapshots) >= 1
    snap_id = snapshots[0]["id"]
    count_before = len(snapshots)

    delete = await api_client.delete(f"/portfolios/{pid}/snapshots/{snap_id}")
    assert delete.status_code == 204

    snap_after = await api_client.get(f"/portfolios/{pid}/snapshots")
    assert snap_after.status_code == 200
    assert len(snap_after.json()) == count_before - 1
    assert all(s["id"] != snap_id for s in snap_after.json())

"""Shared FastAPI dependencies."""

from __future__ import annotations

from typing import Annotated

from fastapi import Header, HTTPException

from portfolio_api.config import settings


def verify_app_password(
    x_app_password: Annotated[str | None, Header(alias="X-App-Password")] = None,
) -> None:
    """When APP_PASSWORD is set, require matching header (pairs with web AppGate)."""
    if not settings.app_password:
        return
    if x_app_password != settings.app_password:
        raise HTTPException(status_code=401, detail="Invalid app password")

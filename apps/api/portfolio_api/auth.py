"""Clerk JWT verification (optional in dev via AUTH_DISABLED)."""

from __future__ import annotations

import uuid
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from portfolio_api.config import settings
from portfolio_api.database import get_db
from portfolio_api.models import SubscriptionTier, User

security = HTTPBearer(auto_error=False)
_jwks_client: PyJWKClient | None = None


def _get_jwks_client() -> PyJWKClient | None:
    global _jwks_client
    if not settings.clerk_jwks_url:
        return None
    if _jwks_client is None:
        _jwks_client = PyJWKClient(settings.clerk_jwks_url)
    return _jwks_client


def decode_clerk_token(token: str) -> dict:
    client = _get_jwks_client()
    if client is None:
        raise HTTPException(status_code=500, detail="Clerk JWKS not configured")
    key = client.get_signing_key_from_jwt(token)
    return jwt.decode(
        token,
        key.key,
        algorithms=["RS256"],
        issuer=settings.clerk_issuer or None,
        options={"verify_aud": False},
    )


async def get_or_create_user(db: AsyncSession, clerk_id: str, email: str | None) -> User:
    result = await db.execute(select(User).where(User.clerk_id == clerk_id))
    user = result.scalar_one_or_none()
    if user:
        return user
    user = User(clerk_id=clerk_id, email=email, tier=SubscriptionTier.free)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    if settings.personal_mode or settings.auth_disabled:
        result = await db.execute(select(User).where(User.clerk_id == "dev-user"))
        user = result.scalar_one_or_none()
        if not user:
            user = User(clerk_id="dev-user", email="dev@localhost", tier=SubscriptionTier.pro)
            db.add(user)
            await db.commit()
            await db.refresh(user)
        return user

    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")

    try:
        payload = decode_clerk_token(credentials.credentials)
    except Exception as exc:
        raise HTTPException(status_code=401, detail=f"Invalid token: {exc}") from exc

    clerk_id = payload.get("sub")
    if not clerk_id:
        raise HTTPException(status_code=401, detail="Invalid token subject")

    email = payload.get("email")
    return await get_or_create_user(db, clerk_id, email)


async def verify_portfolio_owner(
    portfolio_id: uuid.UUID,
    user: User,
    db: AsyncSession,
):
    from portfolio_api.models import Portfolio

    result = await db.execute(
        select(Portfolio).where(Portfolio.id == portfolio_id, Portfolio.user_id == user.id)
    )
    portfolio = result.scalar_one_or_none()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    return portfolio

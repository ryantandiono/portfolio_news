"""Stripe billing webhooks and checkout helpers."""

from __future__ import annotations

from typing import Annotated

import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from portfolio_api.auth import get_current_user
from portfolio_api.config import settings
from portfolio_api.database import get_db
from portfolio_api.models import SubscriptionTier, User

router = APIRouter(prefix="/billing", tags=["billing"])


class CheckoutResponse(BaseModel):
    url: str | None
    message: str


@router.post("/checkout", response_model=CheckoutResponse)
async def create_checkout(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if settings.personal_mode:
        return CheckoutResponse(url=None, message="Billing disabled in personal mode.")
    if not settings.stripe_secret_key or not settings.stripe_pro_price_id:
        return CheckoutResponse(
            url=None,
            message="Stripe not configured. Set STRIPE_SECRET_KEY and STRIPE_PRO_PRICE_ID.",
        )

    stripe.api_key = settings.stripe_secret_key
    if not user.stripe_customer_id:
        customer = stripe.Customer.create(email=user.email, metadata={"user_id": str(user.id)})
        user.stripe_customer_id = customer.id
        await db.commit()

    session = stripe.checkout.Session.create(
        customer=user.stripe_customer_id,
        mode="subscription",
        line_items=[{"price": settings.stripe_pro_price_id, "quantity": 1}],
        success_url="http://localhost:3000/account?success=1",
        cancel_url="http://localhost:3000/pricing",
    )
    return CheckoutResponse(url=session.url, message="ok")


@router.post("/webhook")
async def stripe_webhook(request: Request, db: Annotated[AsyncSession, Depends(get_db)]):
    if not settings.stripe_webhook_secret:
        raise HTTPException(status_code=501, detail="Webhook secret not configured")

    payload = await request.body()
    sig = request.headers.get("stripe-signature", "")
    stripe.api_key = settings.stripe_secret_key

    try:
        event = stripe.Webhook.construct_event(payload, sig, settings.stripe_webhook_secret)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        customer_id = session.get("customer")
        if customer_id:
            result = await db.execute(
                select(User).where(User.stripe_customer_id == customer_id)
            )
            user = result.scalar_one_or_none()
            if user:
                user.tier = SubscriptionTier.pro
                await db.commit()

    elif event["type"] == "customer.subscription.deleted":
        sub = event["data"]["object"]
        customer_id = sub.get("customer")
        result = await db.execute(select(User).where(User.stripe_customer_id == customer_id))
        user = result.scalar_one_or_none()
        if user:
            user.tier = SubscriptionTier.free
            await db.commit()

    return {"received": True}

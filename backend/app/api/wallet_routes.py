"""Wallet balance, transactions, and Razorpay (or mock) top-up."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from .. import config
from ..auth.deps import get_current_user
from ..db import get_session
from ..models.db_models import User
from ..models.schemas import ConfirmPaymentIn, TopupIn
from ..services import payments, wallet

router = APIRouter(prefix="/wallet", tags=["wallet"])


@router.get("")
def get_wallet(user: User = Depends(get_current_user),
               db: Session = Depends(get_session)):
    return {
        "balance_paise": user.balance_paise,
        "currency": config.CURRENCY,
        "razorpay_enabled": config.razorpay_enabled(),
        "transactions": [
            {"amount_paise": t.amount_paise, "kind": t.kind,
             "description": t.description, "created_at": t.created_at.isoformat()}
            for t in wallet.transactions(db, user)
        ],
    }


@router.post("/topup")
def topup(body: TopupIn, user: User = Depends(get_current_user),
          db: Session = Depends(get_session)):
    """Create a top-up order. Returns Razorpay order details (open checkout on
    the client) or, in mock mode, an order the client confirms directly."""
    try:
        return payments.create_order(db, user, body.amount_rupees * 100)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/confirm")
def confirm(body: ConfirmPaymentIn, user: User = Depends(get_current_user),
            db: Session = Depends(get_session)):
    try:
        return payments.confirm_payment(
            db, user, body.order_id, body.razorpay_payment_id,
            body.razorpay_signature)
    except ValueError as e:
        raise HTTPException(400, str(e))

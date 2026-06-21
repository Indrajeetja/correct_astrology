"""Wallet top-up via Razorpay (real) with a mock fallback for local dev.

When RAZORPAY_KEY_ID/SECRET are set, we create a real Razorpay order and verify
the payment signature before crediting. Without keys, top-up runs in mock mode
so the whole flow is testable offline — the seam is identical, only the provider
swaps.
"""
from __future__ import annotations

import hashlib
import hmac

from sqlmodel import Session, select

from .. import config
from ..models.db_models import PaymentOrder, User
from . import wallet

try:
    import razorpay
except Exception:  # pragma: no cover
    razorpay = None


def _client():
    return razorpay.Client(auth=(config.RAZORPAY_KEY_ID, config.RAZORPAY_KEY_SECRET))


def create_order(db: Session, user: User, amount_paise: int) -> dict:
    if amount_paise < 100:
        raise ValueError("minimum top-up is ₹1")

    if config.razorpay_enabled() and razorpay is not None:
        order = _client().order.create({
            "amount": amount_paise, "currency": config.CURRENCY,
            "notes": {"user_id": str(user.id)},
        })
        rec = PaymentOrder(user_id=user.id, order_id=order["id"],
                           amount_paise=amount_paise, status="created")
        db.add(rec); db.commit()
        return {"mock": False, "order_id": order["id"],
                "razorpay_key_id": config.RAZORPAY_KEY_ID,
                "amount_paise": amount_paise, "currency": config.CURRENCY}

    # Mock mode: a synthetic order the client can "confirm" without real money.
    order_id = f"mock_order_{user.id}_{amount_paise}"
    rec = PaymentOrder(user_id=user.id, order_id=order_id,
                       amount_paise=amount_paise, status="created",
                       provider="mock")
    db.add(rec); db.commit()
    return {"mock": True, "order_id": order_id, "amount_paise": amount_paise,
            "currency": config.CURRENCY}


def _verify_signature(order_id: str, payment_id: str, signature: str) -> bool:
    expected = hmac.new(
        config.RAZORPAY_KEY_SECRET.encode(),
        f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")


def confirm_payment(db: Session, user: User, order_id: str,
                    payment_id: str = "", signature: str = "") -> dict:
    rec = db.exec(
        select(PaymentOrder).where(PaymentOrder.order_id == order_id)
    ).first()
    if not rec or rec.user_id != user.id:
        raise ValueError("order not found")
    if rec.status in ("paid", "mock_paid"):
        raise ValueError("order already settled")

    if rec.provider == "razorpay":
        if not _verify_signature(order_id, payment_id, signature):
            rec.status = "failed"; db.add(rec); db.commit()
            raise ValueError("invalid payment signature")
        rec.status = "paid"
    else:
        rec.status = "mock_paid"
    db.add(rec); db.commit()

    wallet.credit(db, user, rec.amount_paise, kind="topup",
                  description="Wallet top-up", reference=order_id)
    return {"status": rec.status, "credited_paise": rec.amount_paise,
            "balance_paise": user.balance_paise}

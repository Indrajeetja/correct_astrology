"""Per-minute chat metering: first N seconds free, then charge from the wallet.

Billing is wall-clock and idempotent — call ``bill_session`` on every status
poll, message, and end. It only ever charges the delta beyond what's already
billed, and caps charges at the user's affordable balance (ending the session as
``out_of_funds`` when they can't cover the next minute).
"""
from __future__ import annotations

import math
from datetime import datetime, timezone

from sqlmodel import Session

from ..models.db_models import ChatSession, User
from . import wallet


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def bill_session(db: Session, user: User, session: ChatSession) -> dict:
    end = _aware(session.ended_at) if session.ended_at else _now()
    elapsed = max(0, int((end - _aware(session.started_at)).total_seconds()))
    billable_seconds = max(0, elapsed - session.free_seconds)
    billable_minutes = math.ceil(billable_seconds / 60) if billable_seconds else 0
    rate = session.rate_paise_per_min

    # How many minutes can the user actually afford, given what's already billed?
    affordable_minutes = (session.charged_paise + user.balance_paise) // rate
    capped_minutes = min(billable_minutes, affordable_minutes)
    target_charge = capped_minutes * rate
    delta = target_charge - session.charged_paise

    if delta > 0:
        wallet.debit(db, user, delta, kind="chat_debit",
                     description=f"Chat session #{session.id} "
                                 f"({capped_minutes} min)",
                     reference=str(session.id))
        session.charged_paise = target_charge

    out_of_funds = billable_minutes > affordable_minutes
    if out_of_funds and session.status == "active":
        session.status = "out_of_funds"
        session.ended_at = session.ended_at or _now()
    db.add(session)
    db.commit()
    db.refresh(session)

    return {
        "session_id": session.id,
        "status": session.status,
        "elapsed_seconds": elapsed,
        "free_seconds": session.free_seconds,
        "billable_seconds": billable_seconds,
        "charged_paise": session.charged_paise,
        "rate_paise_per_min": rate,
        "balance_paise": user.balance_paise,
        "can_chat": session.status == "active",
    }

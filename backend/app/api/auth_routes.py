"""Email-OTP authentication routes."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from .. import config
from ..auth import security
from ..auth.deps import get_current_user
from ..db import get_session
from ..models.db_models import OtpCode, User
from ..models.schemas import RequestOtpIn, VerifyOtpIn
from ..services import wallet

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/request-otp")
def request_otp(body: RequestOtpIn, db: Session = Depends(get_session)):
    code = security.generate_otp()
    db.add(OtpCode(email=body.email.lower(),
                   code_hash=security.hash_otp(body.email, code),
                   expires_at=security.otp_expiry()))
    db.commit()
    security.send_otp_email(body.email, code)
    resp = {"sent": True, "email": body.email,
            "expires_in_seconds": config.OTP_TTL_SECONDS}
    if config.DEV_RETURN_OTP:
        resp["dev_otp"] = code  # local-dev convenience only
    return resp


@router.post("/verify-otp")
def verify_otp(body: VerifyOtpIn, db: Session = Depends(get_session)):
    email = body.email.lower()
    rec = db.exec(
        select(OtpCode).where(OtpCode.email == email, OtpCode.consumed == False)  # noqa: E712
        .order_by(OtpCode.id.desc())
    ).first()
    now = datetime.now(timezone.utc)
    exp = rec.expires_at.replace(tzinfo=timezone.utc) if rec and rec.expires_at.tzinfo is None else (rec.expires_at if rec else None)
    if not rec or exp < now:
        raise HTTPException(400, "No valid code; request a new one.")
    if not security.verify_otp(body.email, body.code, rec.code_hash):
        raise HTTPException(400, "Incorrect code.")
    rec.consumed = True
    db.add(rec)

    user = db.exec(select(User).where(User.email == email)).first()
    new_user = user is None
    if new_user:
        user = User(email=email, name=body.email.split("@")[0])
        db.add(user); db.commit(); db.refresh(user)
    db.commit()

    if new_user and config.WELCOME_BONUS_PAISE > 0:
        wallet.credit(db, user, config.WELCOME_BONUS_PAISE, kind="bonus",
                      description="Welcome bonus")

    return {
        "token": security.issue_token(user.id),
        "user": {"id": user.id, "email": user.email, "name": user.name,
                 "balance_paise": user.balance_paise},
        "new_user": new_user,
    }


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "email": user.email, "name": user.name,
            "balance_paise": user.balance_paise}

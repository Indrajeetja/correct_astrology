"""OTP generation/verification, JWT issue/decode, and OTP email delivery."""
from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

import jwt

from .. import config

log = logging.getLogger("auth")


# --- OTP ---------------------------------------------------------------------
def generate_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp(email: str, code: str) -> str:
    # Bind the hash to the email and the server secret (no plaintext stored).
    msg = f"{email.lower()}:{code}".encode()
    return hmac.new(config.JWT_SECRET.encode(), msg, hashlib.sha256).hexdigest()


def verify_otp(email: str, code: str, code_hash: str) -> bool:
    return hmac.compare_digest(hash_otp(email, code), code_hash)


def otp_expiry() -> datetime:
    return datetime.now(timezone.utc) + timedelta(seconds=config.OTP_TTL_SECONDS)


def send_otp_email(email: str, code: str) -> None:
    """Email the OTP. Falls back to logging when SMTP isn't configured so the
    flow works locally (and DEV_RETURN_OTP also returns it in the response)."""
    if not config.SMTP_HOST:
        log.warning("OTP for %s is %s (SMTP not configured)", email, code)
        return
    msg = EmailMessage()
    msg["Subject"] = "Your Siddhanta Corrected login code"
    msg["From"] = config.SMTP_FROM
    msg["To"] = email
    msg.set_content(
        f"Your one-time login code is {code}. It expires in "
        f"{config.OTP_TTL_SECONDS // 60} minutes.")
    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT) as s:
        s.starttls()
        if config.SMTP_USER:
            s.login(config.SMTP_USER, config.SMTP_PASSWORD)
        s.send_message(msg)


# --- JWT ---------------------------------------------------------------------
def issue_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=config.JWT_TTL_SECONDS)).timestamp()),
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm=config.JWT_ALGO)


def decode_token(token: str) -> int:
    data = jwt.decode(token, config.JWT_SECRET, algorithms=[config.JWT_ALGO])
    return int(data["sub"])

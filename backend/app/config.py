"""Runtime configuration via environment variables (all have safe local defaults)."""
from __future__ import annotations

import os

# --- Auth / JWT --------------------------------------------------------------
JWT_SECRET = os.environ.get("JWT_SECRET", "dev-insecure-secret-change-me")
JWT_ALGO = "HS256"
JWT_TTL_SECONDS = int(os.environ.get("JWT_TTL_SECONDS", str(30 * 24 * 3600)))

# Local-dev convenience: return the OTP in the API response + log it, so you can
# test without a real mailbox. MUST be disabled in production.
DEV_RETURN_OTP = os.environ.get("DEV_RETURN_OTP", "true").lower() == "true"
OTP_TTL_SECONDS = int(os.environ.get("OTP_TTL_SECONDS", "600"))

# --- Email (SMTP). If unset, OTP is only logged/returned in dev mode. --------
SMTP_HOST = os.environ.get("SMTP_HOST")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD")
SMTP_FROM = os.environ.get("SMTP_FROM", "no-reply@siddhanta-corrected.app")

# --- Database ----------------------------------------------------------------
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./siddhanta.db")

# --- Wallet / billing (amounts in paise; 100 paise = ₹1) ---------------------
CURRENCY = os.environ.get("CURRENCY", "INR")
WELCOME_BONUS_PAISE = int(os.environ.get("WELCOME_BONUS_PAISE", "0"))
CHAT_RATE_PAISE_PER_MIN = int(os.environ.get("CHAT_RATE_PAISE_PER_MIN", "1000"))  # ₹10/min
CHAT_FREE_SECONDS = int(os.environ.get("CHAT_FREE_SECONDS", "60"))               # 1 min free

# --- Razorpay (real payments). If unset, top-up runs in mock mode. -----------
RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET")


def razorpay_enabled() -> bool:
    return bool(RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET)


# --- Google Maps geocoding (optional fallback for places the offline DB lacks).
# Paid API; the key stays server-side. Unset = offline-only geocoding.
GOOGLE_MAPS_API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY")


def google_geocoding_enabled() -> bool:
    return bool(GOOGLE_MAPS_API_KEY)

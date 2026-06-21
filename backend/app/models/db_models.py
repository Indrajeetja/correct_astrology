"""Persisted models: users, OTP, wallet, transactions, chat sessions/messages."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlmodel import SQLModel, Field


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    name: str = ""
    balance_paise: int = 0          # wallet balance, in paise
    created_at: datetime = Field(default_factory=_now)


class OtpCode(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True)
    code_hash: str
    expires_at: datetime
    consumed: bool = False
    created_at: datetime = Field(default_factory=_now)


class Transaction(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    amount_paise: int               # positive = credit, negative = debit
    kind: str                       # topup | bonus | chat_debit
    description: str = ""
    reference: str = ""             # e.g. razorpay payment id, chat session id
    created_at: datetime = Field(default_factory=_now)


class PaymentOrder(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    provider: str = "razorpay"
    order_id: str = Field(index=True)
    amount_paise: int
    status: str = "created"         # created | paid | failed | mock_paid
    created_at: datetime = Field(default_factory=_now)


class ChatSession(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    started_at: datetime = Field(default_factory=_now)
    ended_at: datetime | None = None
    status: str = "active"          # active | ended | out_of_funds
    free_seconds: int = 60
    rate_paise_per_min: int = 1000
    charged_paise: int = 0          # cumulative amount already billed
    context: str = ""               # compact chart grounding for the AI


class ChatMessage(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    session_id: int = Field(index=True)
    role: str                       # user | assistant
    content: str
    created_at: datetime = Field(default_factory=_now)

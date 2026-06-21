"""FastAPI dependency: resolve the current user from a Bearer JWT."""
from __future__ import annotations

from fastapi import Depends, Header, HTTPException
from sqlmodel import Session

from ..db import get_session
from ..models.db_models import User
from .security import decode_token


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_session),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    try:
        user_id = decode_token(token)
    except Exception:
        raise HTTPException(401, "Invalid or expired token")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(401, "User not found")
    return user

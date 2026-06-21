"""Wallet credit/debit with transaction ledger."""
from __future__ import annotations

from sqlmodel import Session, select

from ..models.db_models import Transaction, User


def credit(db: Session, user: User, amount_paise: int, kind: str,
           description: str = "", reference: str = "") -> Transaction:
    if amount_paise <= 0:
        raise ValueError("credit amount must be positive")
    user.balance_paise += amount_paise
    txn = Transaction(user_id=user.id, amount_paise=amount_paise, kind=kind,
                      description=description, reference=reference)
    db.add(user)
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


def debit(db: Session, user: User, amount_paise: int, kind: str,
          description: str = "", reference: str = "") -> Transaction:
    if amount_paise <= 0:
        raise ValueError("debit amount must be positive")
    if user.balance_paise < amount_paise:
        raise ValueError("insufficient balance")
    user.balance_paise -= amount_paise
    txn = Transaction(user_id=user.id, amount_paise=-amount_paise, kind=kind,
                      description=description, reference=reference)
    db.add(user)
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


def transactions(db: Session, user: User, limit: int = 50) -> list:
    return list(db.exec(
        select(Transaction).where(Transaction.user_id == user.id)
        .order_by(Transaction.id.desc()).limit(limit)
    ))

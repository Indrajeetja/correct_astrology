"""Metered AI-astrologer chat: 60s free, then per-minute wallet billing."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from .. import config
from ..auth.deps import get_current_user
from ..core import constants as C
from ..core.chart import build_chart, birth_from_request
from ..core.correction import compute_correction
from ..db import get_session
from ..models.db_models import ChatMessage, ChatSession, User
from ..models.schemas import ChatMessageIn, ChatStartIn
from ..reasoning import llm
from ..reasoning.facts import extract_facts
from ..reasoning.rules import run_rules
from ..services import chat_billing

router = APIRouter(prefix="/chat", tags=["chat"])

PERSONA = (
    "You are a warm, concise Vedic-astrologer chat companion for the 'Siddhanta "
    "Corrected' app. Answer the user's questions using ONLY the chart context "
    "below; if something isn't in the context, say so rather than inventing "
    "placements. Keep replies to a few sentences. Frame difficulties as growth. "
    "This is for cultural/educational exploration, not professional advice."
)


def _build_context(req: ChatStartIn) -> str:
    birth = birth_from_request(req)
    chart = build_chart(birth, "sidereal", req.ayanamsa)
    corr = compute_correction(chart.julian_day_ut, req.local_datetime.year,
                              req.ayanamsa, chart)
    facts = extract_facts(chart, corr, None)
    findings = run_rules(facts, birth=birth)
    lines = [
        f"Native: {req.name}",
        f"Ascendant: {chart.ascendant_sign}; Moon: {chart.bodies[C.MOON].sign} "
        f"({chart.bodies[C.MOON].nakshatra}); Sun: {chart.bodies[C.SUN].sign}.",
        f"Correction: {corr.summary}",
        "Key findings:",
    ]
    lines += [f"- ({f.tradition}) {f.statement}" for f in findings[:14]]
    return "\n".join(lines)


def _bill_or_403(db, user, session):
    status = chat_billing.bill_session(db, user, session)
    return status


@router.post("/start")
def start_chat(req: ChatStartIn, user: User = Depends(get_current_user),
               db: Session = Depends(get_session)):
    try:
        context = _build_context(req)
    except ValueError as e:
        raise HTTPException(400, str(e))
    session = ChatSession(
        user_id=user.id, context=context,
        free_seconds=config.CHAT_FREE_SECONDS,
        rate_paise_per_min=config.CHAT_RATE_PAISE_PER_MIN,
    )
    db.add(session); db.commit(); db.refresh(session)
    return {
        "session_id": session.id,
        "free_seconds": session.free_seconds,
        "rate_paise_per_min": session.rate_paise_per_min,
        "currency": config.CURRENCY,
        "llm_available": llm.available(),
        "greeting": (f"Namaste {req.name}. Your first "
                     f"{config.CHAT_FREE_SECONDS} seconds are free — ask me "
                     f"anything about your chart."),
        "status": _bill_or_403(db, user, session),
    }


def _get_session(db, user, sid) -> ChatSession:
    s = db.get(ChatSession, sid)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Session not found")
    return s


@router.get("/{sid}/status")
def status(sid: int, user: User = Depends(get_current_user),
           db: Session = Depends(get_session)):
    return _bill_or_403(db, user, _get_session(db, user, sid))


@router.get("/{sid}/messages")
def messages(sid: int, user: User = Depends(get_current_user),
             db: Session = Depends(get_session)):
    _get_session(db, user, sid)
    rows = db.exec(select(ChatMessage).where(ChatMessage.session_id == sid)
                   .order_by(ChatMessage.id)).all()
    return {"messages": [{"role": m.role, "content": m.content,
                          "created_at": m.created_at.isoformat()} for m in rows]}


@router.post("/{sid}/message")
def send_message(sid: int, body: ChatMessageIn,
                 user: User = Depends(get_current_user),
                 db: Session = Depends(get_session)):
    session = _get_session(db, user, sid)
    bill = chat_billing.bill_session(db, user, session)
    if not bill["can_chat"]:
        raise HTTPException(
            402, "Out of balance — top up your wallet to continue chatting.")

    db.add(ChatMessage(session_id=sid, role="user", content=body.content))
    db.commit()

    history = db.exec(select(ChatMessage).where(ChatMessage.session_id == sid)
                      .order_by(ChatMessage.id)).all()
    msgs = [{"role": m.role, "content": m.content} for m in history]
    system = PERSONA + "\n\nCHART CONTEXT:\n" + session.context

    reply = llm.chat(system, msgs)
    if not reply:
        # Offline fallback: surface the most relevant grounded finding.
        ctx_lines = [l for l in session.context.splitlines() if l.startswith("- ")]
        reply = ("(AI synthesis is offline — set ANTHROPIC_API_KEY for "
                 "conversational replies.) From your chart: "
                 + (ctx_lines[0][2:] if ctx_lines else "no specific finding."))

    db.add(ChatMessage(session_id=sid, role="assistant", content=reply))
    db.commit()
    return {"reply": reply, "status": chat_billing.bill_session(db, user, session)}


@router.post("/{sid}/end")
def end_chat(sid: int, user: User = Depends(get_current_user),
             db: Session = Depends(get_session)):
    session = _get_session(db, user, sid)
    if session.status == "active":
        session.ended_at = datetime.now(timezone.utc)
        session.status = "ended"
        db.add(session); db.commit(); db.refresh(session)
    return chat_billing.bill_session(db, user, session)

"""Auth (OTP), wallet (mock top-up), and chat-billing tests."""
from datetime import datetime, timedelta, timezone

from sqlmodel import Session

SEED = {
    "name": "Seed", "local_datetime": "1990-08-15T07:45:30",
    "tz_name": "Asia/Kolkata", "latitude": 19.076, "longitude": 72.8777,
    "ayanamsa": "lahiri",
}


def _login(client, email="user@example.com"):
    r = client.post("/api/auth/request-otp", json={"email": email})
    assert r.status_code == 200, r.text
    code = r.json()["dev_otp"]
    r = client.post("/api/auth/verify-otp", json={"email": email, "code": code})
    assert r.status_code == 200, r.text
    return r.json()["token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_otp_login_creates_user(client):
    token = _login(client)
    me = client.get("/api/auth/me", headers=_auth(token))
    assert me.status_code == 200
    assert me.json()["email"] == "user@example.com"
    assert me.json()["balance_paise"] == 0


def test_wrong_otp_rejected(client):
    client.post("/api/auth/request-otp", json={"email": "x@y.com"})
    r = client.post("/api/auth/verify-otp", json={"email": "x@y.com", "code": "000000"})
    assert r.status_code == 400


def test_protected_route_needs_token(client):
    assert client.get("/api/wallet").status_code == 401
    assert client.get("/api/auth/me").status_code == 401


def test_mock_topup_credits_wallet(client):
    token = _login(client, "wallet@example.com")
    order = client.post("/api/wallet/topup", json={"amount_rupees": 50},
                        headers=_auth(token)).json()
    assert order["mock"] is True  # no Razorpay keys in tests
    conf = client.post("/api/wallet/confirm", json={"order_id": order["order_id"]},
                       headers=_auth(token)).json()
    assert conf["balance_paise"] == 5000
    w = client.get("/api/wallet", headers=_auth(token)).json()
    assert w["balance_paise"] == 5000
    assert any(t["kind"] == "topup" for t in w["transactions"])


def test_chat_start_and_free_window(client):
    token = _login(client, "chat@example.com")
    r = client.post("/api/chat/start", json=SEED, headers=_auth(token))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["free_seconds"] == 60
    assert body["status"]["can_chat"] is True
    # within the free window nothing is charged
    assert body["status"]["charged_paise"] == 0


def test_chat_message_within_free_window_is_free(client):
    token = _login(client, "chat2@example.com")
    sid = client.post("/api/chat/start", json=SEED, headers=_auth(token)).json()["session_id"]
    r = client.post(f"/api/chat/{sid}/message", json={"content": "hello"},
                    headers=_auth(token))
    assert r.status_code == 200, r.text
    assert r.json()["reply"]
    assert r.json()["status"]["charged_paise"] == 0


# --- Billing meter (unit, with simulated elapsed time) ----------------------
def test_billing_charges_after_free_window():
    from app.db import engine
    from app.models.db_models import ChatSession, User
    from app.services import chat_billing

    with Session(engine) as db:
        user = User(email="bill1@example.com", balance_paise=5000)
        db.add(user); db.commit(); db.refresh(user)
        started = datetime.now(timezone.utc) - timedelta(seconds=150)  # 90s billable
        s = ChatSession(user_id=user.id, started_at=started, free_seconds=60,
                        rate_paise_per_min=1000)
        db.add(s); db.commit(); db.refresh(s)
        status = chat_billing.bill_session(db, user, s)
        assert status["billable_seconds"] == 90
        assert status["charged_paise"] == 2000   # ceil(90/60)=2 min × ₹10
        assert status["balance_paise"] == 3000
        assert status["can_chat"] is True


def test_billing_cuts_off_at_zero_balance():
    from app.db import engine
    from app.models.db_models import ChatSession, User
    from app.services import chat_billing

    with Session(engine) as db:
        user = User(email="bill2@example.com", balance_paise=1500)  # affords 1 min
        db.add(user); db.commit(); db.refresh(user)
        started = datetime.now(timezone.utc) - timedelta(seconds=240)  # 180s = 3 min
        s = ChatSession(user_id=user.id, started_at=started, free_seconds=60,
                        rate_paise_per_min=1000)
        db.add(s); db.commit(); db.refresh(s)
        status = chat_billing.bill_session(db, user, s)
        assert status["charged_paise"] == 1000   # only 1 affordable minute
        assert status["balance_paise"] == 500
        assert status["status"] == "out_of_funds"
        assert status["can_chat"] is False

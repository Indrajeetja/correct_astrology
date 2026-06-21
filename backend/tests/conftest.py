"""Test fixtures — isolate the DB and force dev OTP mode before app import."""
import os
import tempfile

# Must be set BEFORE any app module imports config.
_dbfd, _dbpath = tempfile.mkstemp(suffix=".db")
os.environ["DATABASE_URL"] = f"sqlite:///{_dbpath}"
os.environ["DEV_RETURN_OTP"] = "true"
os.environ["JWT_SECRET"] = "test-secret"
os.environ.setdefault("CHAT_RATE_PAISE_PER_MIN", "1000")
os.environ.setdefault("CHAT_FREE_SECONDS", "60")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture()
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c

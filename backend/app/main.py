"""Siddhanta Corrected — FastAPI application entrypoint."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api.routes import router
from .api.auth_routes import router as auth_router
from .api.wallet_routes import router as wallet_router
from .api.chat_routes import router as chat_router
from .db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(
    title="Siddhanta Corrected",
    version="0.2.0",
    lifespan=lifespan,
    description=(
        "A precession-corrected Vedic astrology engine. Presents Traditional "
        "(Aries=1st, fixed) and Corrected (vernal-equinox-anchored) charts side "
        "by side. The Corrected model is a documented reinterpretation, not "
        "mainstream Jyotish and not scientifically established."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # local dev only; tighten for deployment
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(wallet_router, prefix="/api")
app.include_router(chat_router, prefix="/api")


@app.get("/")
def root():
    return {"app": "Siddhanta Corrected", "docs": "/docs", "api": "/api"}

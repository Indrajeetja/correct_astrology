"""Pydantic request models for the API."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


class BirthRequest(BaseModel):
    name: str = Field(default="Native")
    # Naive local civil datetime at the birth place, precise to the second.
    local_datetime: datetime = Field(
        ..., description="Local civil time at birthplace, ISO 8601, second precision",
        examples=["1990-08-15T07:45:30"],
    )
    place: str = Field(default="", description="Birthplace; geocoded to "
                       "lat/lon/timezone when coordinates are omitted.",
                       examples=["Mumbai, India"])
    # Optional — resolved from `place` if not supplied directly.
    tz_name: str | None = Field(default=None, examples=["Asia/Kolkata"])
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    ayanamsa: str = Field(default="lahiri", examples=["lahiri", "raman", "kp", "corrected"])

    @field_validator("local_datetime")
    @classmethod
    def _year_in_range(cls, v: datetime) -> datetime:
        # Swiss Ephemeris (Moshier) supports roughly 3000 BCE–3000 CE.
        if not (1 <= v.year <= 3000):
            raise ValueError("birth year must be between 1 and 3000 CE")
        return v

    @field_validator("ayanamsa")
    @classmethod
    def _known_ayanamsa(cls, v: str) -> str:
        if v.lower() not in {"lahiri", "raman", "kp", "corrected"}:
            raise ValueError("ayanamsa must be one of: lahiri, raman, kp, corrected")
        return v


class InterpretRequest(BirthRequest):
    """Full interpretation report request."""
    sections: list[str] | None = Field(
        default=None,
        description="Subset of sections to generate; omit for all.",
    )
    traditions: list[str] | None = Field(
        default=None,
        description="Filter findings to these traditions (Vedic, KP, Nadi, "
                    "Lal Kitab, Numerology, Dasha); omit for all.",
    )
    use_llm: bool = Field(
        default=True,
        description="Use Claude for narrative synthesis if a key is configured; "
                    "otherwise falls back to deterministic rule-based text.",
    )
    format: str = Field(default="json", examples=["json", "markdown"])


class EarthLuckRequest(BirthRequest):
    """Vastu/Nadi Earth-luck overlay with an optional floor plan."""
    floor_plan: dict[str, str] = Field(
        default_factory=dict,
        description="Map of direction (N/NE/E/SE/S/SW/W/NW/Center) to room "
                    "function (kitchen/toilet/pooja/bedroom/entrance/water/"
                    "living/study/store).",
        examples=[{"SE": "kitchen", "NE": "pooja", "SW": "bedroom"}],
    )


class AscendantLuckRequest(BaseModel):
    """Child chart + parents' charts for the inherited (ascendant) luck read."""
    child: BirthRequest
    parents: list[BirthRequest] = Field(default_factory=list, max_length=2)


class TwinsRequest(BaseModel):
    """Two birth moments (e.g. twins) to diff D60 against D1/Nakshatra."""
    name_a: str = "Twin A"
    name_b: str = "Twin B"
    local_datetime_a: datetime
    local_datetime_b: datetime
    place: str = ""
    tz_name: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    ayanamsa: str = "lahiri"


# --- Auth / wallet / chat ---------------------------------------------------
class RequestOtpIn(BaseModel):
    email: EmailStr
    name: str = ""


class VerifyOtpIn(BaseModel):
    email: EmailStr
    code: str = Field(..., min_length=4, max_length=8)


class TopupIn(BaseModel):
    amount_rupees: int = Field(..., ge=1, le=100000)


class ConfirmPaymentIn(BaseModel):
    order_id: str
    razorpay_payment_id: str = ""
    razorpay_signature: str = ""


class ChatStartIn(BirthRequest):
    """Birth data to ground the AI astrologer chat."""


class ChatMessageIn(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)

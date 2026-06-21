"""Precession, ayanamsa selection, and the current astrological "Age".

This module owns the thesis-specific astronomy: where the tropical vernal point
currently sits against the *sidereal* zodiac, which sign (Age) that is, and how
far it has drifted since the last Siddhanta correction (~500 CE).
"""
from __future__ import annotations

from dataclasses import dataclass

from . import constants as C
from . import ephemeris as E

# Precession rate and the thesis anchor epoch.
PRECESSION_ARCSEC_PER_YEAR = 50.29
ARCSEC_PER_DEGREE = 3600.0
LAST_SIDDHANTA_CORRECTION_CE = 500  # narrative anchor: last great correction
FULL_CYCLE_YEARS = ARCSEC_PER_DEGREE * 360.0 / PRECESSION_ARCSEC_PER_YEAR  # ~25,772
YEARS_PER_AGE = FULL_CYCLE_YEARS / 12.0  # ~2,147


@dataclass
class CurrentAge:
    """Where the tropical vernal equinox sits against the sidereal zodiac."""
    ayanamsa: float                 # offset used (deg)
    equinox_sidereal_longitude: float
    sign_index: int                 # the Age we are *in*
    sign_name: str
    ruling_planet: str
    percent_through_sign: float     # 0..100, progress across this 30° Age
    next_sign_index: int
    next_sign_name: str
    next_ruling_planet: str
    on_cusp: bool                   # within 5° of the next Age


def resolve_ayanamsa_id(name: str) -> int:
    """Map an API ayanamsa name to a Swiss Ephemeris id.

    "corrected" uses the true Chitrapaksha/Lahiri offset (the actual measured
    sky offset for the epoch) as its sidereal base. The *correction* in this
    app is not a different ayanamsa number — planets sit in the same sidereal
    signs — it is the re-anchoring of the Kalapurusha house frame (see
    correction.py).
    """
    key = name.lower()
    if key == "corrected":
        return E.AYANAMSA_IDS["lahiri"]
    if key not in E.AYANAMSA_IDS:
        raise ValueError(f"unknown ayanamsa '{name}'")
    return E.AYANAMSA_IDS[key]


def equinox_sidereal_longitude(ayanamsa: float) -> float:
    """Sidereal longitude of the tropical vernal point (0° tropical Aries).

    Sidereal = tropical - ayanamsa, so the vernal point sits at -ayanamsa,
    i.e. (360 - ayanamsa) degrees of the sidereal zodiac.
    """
    return (360.0 - ayanamsa) % 360.0


def current_age(jd_ut: float, ayanamsa_name: str = "lahiri") -> CurrentAge:
    ayan_id = resolve_ayanamsa_id(ayanamsa_name)
    ayan = E.ayanamsa_value(jd_ut, ayan_id)
    eq_lon = equinox_sidereal_longitude(ayan)
    sign_idx = C.sign_of(eq_lon)
    within = eq_lon - sign_idx * 30.0
    # The equinox precesses *backwards* (decreasing sidereal longitude), so
    # "progress toward the next Age" is the remaining part of the sign.
    percent = (30.0 - within) / 30.0 * 100.0
    nxt = (sign_idx - 1) % 12  # backwards through the zodiac
    return CurrentAge(
        ayanamsa=ayan,
        equinox_sidereal_longitude=eq_lon,
        sign_index=sign_idx,
        sign_name=C.SIGNS[sign_idx],
        ruling_planet=C.lord_of_sign(sign_idx),
        percent_through_sign=round(percent, 2),
        next_sign_index=nxt,
        next_sign_name=C.SIGNS[nxt],
        next_ruling_planet=C.lord_of_sign(nxt),
        on_cusp=(30.0 - within) <= 5.0,
    )


def drift_since_last_correction(current_year: float) -> dict:
    """Accumulated precession (degrees) since the ~500 CE correction.

    This is the narrative quantity behind the whole app: how far the sky has
    slid from the fixed Aries=1 Kalapurusha assumption.
    """
    years = current_year - LAST_SIDDHANTA_CORRECTION_CE
    arcsec = years * PRECESSION_ARCSEC_PER_YEAR
    degrees = arcsec / ARCSEC_PER_DEGREE
    return {
        "reference_epoch_ce": LAST_SIDDHANTA_CORRECTION_CE,
        "years_elapsed": round(years, 1),
        "drift_degrees": round(degrees, 3),
        "precession_arcsec_per_year": PRECESSION_ARCSEC_PER_YEAR,
        "years_per_age": round(YEARS_PER_AGE, 1),
        "full_cycle_years": round(FULL_CYCLE_YEARS, 1),
    }

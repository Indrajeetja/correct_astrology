"""Swiss Ephemeris wrapper.

Everything that touches ``pyswisseph`` lives here so the rest of the codebase
deals only with plain dataclasses and floats. By default we use the built-in
Moshier ephemeris (``FLG_MOSEPH``) which needs no external data files and is
accurate to roughly an arc-second for modern dates — accurate enough for sign,
nakshatra and house determination while keeping the app fully self-contained
and offline. Point ``SWE_EPHE_PATH`` at real Swiss Ephemeris files for
sub-arc-second precision.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

import swisseph as swe

from . import constants as C

# Map our string ids to Swiss Ephemeris numeric body ids.
_SWE_ID = {
    C.SUN: swe.SUN,
    C.MOON: swe.MOON,
    C.MARS: swe.MARS,
    C.MERCURY: swe.MERCURY,
    C.JUPITER: swe.JUPITER,
    C.VENUS: swe.VENUS,
    C.SATURN: swe.SATURN,
    C.RAHU: swe.MEAN_NODE,  # mean node; Ketu is derived as Rahu + 180
}

# Named ayanamsas exposed to the API. "corrected" is handled specially.
AYANAMSA_IDS = {
    "lahiri": swe.SIDM_LAHIRI,
    "raman": swe.SIDM_RAMAN,
    "kp": swe.SIDM_KRISHNAMURTI,
}

_BASE_FLAGS = swe.FLG_MOSEPH | swe.FLG_SPEED

_ephe_path = os.environ.get("SWE_EPHE_PATH")
if _ephe_path:
    swe.set_ephe_path(_ephe_path)
    _BASE_FLAGS = swe.FLG_SWIEPH | swe.FLG_SPEED


@dataclass
class PlanetPosition:
    name: str
    longitude: float        # ecliptic longitude in the requested frame (deg)
    speed: float            # deg/day; negative => retrograde
    sign_index: int
    retrograde: bool


@dataclass
class ChartGeometry:
    julian_day_ut: float
    ayanamsa: float
    ascendant: float        # sidereal/tropical longitude per frame (deg)
    midheaven: float
    house_cusps: tuple      # 12 cusp longitudes (whole-sign => sign starts)
    positions: dict         # name -> PlanetPosition


def to_julian_day_ut(
    local_dt: datetime, tz_name: str
) -> float:
    """Convert a naive local civil datetime + IANA tz to Julian Day (UT).

    Uses Python's ``zoneinfo`` (the system tz database) so historical offset
    and DST transitions are handled correctly.
    """
    try:
        zone = ZoneInfo(tz_name)
    except Exception:
        raise ValueError(
            f"Unknown timezone '{tz_name}'. Use an IANA name like "
            f"'Asia/Kolkata' or 'America/New_York'.")
    if local_dt.tzinfo is None:
        aware = local_dt.replace(tzinfo=zone)
    else:
        aware = local_dt.astimezone(zone)
    utc = aware.astimezone(ZoneInfo("UTC"))
    hour = utc.hour + utc.minute / 60.0 + utc.second / 3600.0 + utc.microsecond / 3.6e9
    return swe.julday(utc.year, utc.month, utc.day, hour, swe.GREG_CAL)


def set_sidereal(ayanamsa_id: int) -> None:
    swe.set_sid_mode(ayanamsa_id, 0, 0)


def ayanamsa_value(jd_ut: float, ayanamsa_id: int) -> float:
    swe.set_sid_mode(ayanamsa_id, 0, 0)
    return swe.get_ayanamsa_ut(jd_ut)


def planet_positions(jd_ut: float, sidereal: bool, ayanamsa_id: int) -> dict:
    """Return {name: PlanetPosition} for all nine grahas."""
    flags = _BASE_FLAGS
    if sidereal:
        set_sidereal(ayanamsa_id)
        flags |= swe.FLG_SIDEREAL

    out: dict[str, PlanetPosition] = {}
    for name, swe_id in _SWE_ID.items():
        xx, _ = swe.calc_ut(jd_ut, swe_id, flags)
        lon, speed = xx[0] % 360.0, xx[3]
        out[name] = PlanetPosition(
            name=name,
            longitude=lon,
            speed=speed,
            sign_index=C.sign_of(lon),
            retrograde=speed < 0,
        )
    # Ketu is exactly opposite Rahu.
    rahu = out[C.RAHU]
    ketu_lon = (rahu.longitude + 180.0) % 360.0
    out[C.KETU] = PlanetPosition(
        name=C.KETU,
        longitude=ketu_lon,
        speed=rahu.speed,
        sign_index=C.sign_of(ketu_lon),
        retrograde=True,  # nodes are always treated as retrograde
    )
    return out


def ascendant_and_houses(
    jd_ut: float, lat: float, lon: float, sidereal: bool, ayanamsa_id: int,
    house_system: bytes = b"W",
):
    """Return (ascendant, midheaven, cusps[12]) in the requested frame.

    Whole-sign houses (``b"W"``) are the Jyotish default: each house spans one
    full sign starting from the ascendant's sign.
    """
    flags = 0
    if sidereal:
        set_sidereal(ayanamsa_id)
        flags |= swe.FLG_SIDEREAL
    cusps, ascmc = swe.houses_ex(jd_ut, lat, lon, house_system, flags)
    return ascmc[0] % 360.0, ascmc[1] % 360.0, tuple(c % 360.0 for c in cusps)


def build_geometry(
    jd_ut: float, lat: float, lon: float, sidereal: bool, ayanamsa_id: int
) -> ChartGeometry:
    try:
        asc, mc, cusps = ascendant_and_houses(jd_ut, lat, lon, sidereal, ayanamsa_id)
        positions = planet_positions(jd_ut, sidereal, ayanamsa_id)
    except swe.Error as e:
        raise ValueError(
            f"Ephemeris could not compute this date — it is likely outside the "
            f"supported range (~3000 BCE to ~3000 CE). Details: {e}")
    ayan = ayanamsa_value(jd_ut, ayanamsa_id) if sidereal else 0.0
    return ChartGeometry(
        julian_day_ut=jd_ut,
        ayanamsa=ayan,
        ascendant=asc,
        midheaven=mc,
        house_cusps=cusps,
        positions=positions,
    )

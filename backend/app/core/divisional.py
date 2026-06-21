"""Divisional charts (vargas): D9 Navamsha and D60 Shashtiamsha.

D60 conventions vary between texts; we implement the Parashari "count from the
sign" scheme (BPHS): degrees-in-sign x 2, integer part counted forward from the
occupied sign. The point of D60 here is its extreme time-sensitivity, which the
Twins module relies on.
"""
from __future__ import annotations

from . import constants as C

NAVAMSA_SPAN = 30.0 / 9.0   # 3°20'
SHASHTIAMSHA_SPAN = 0.5     # 30' per part, 60 per sign


def navamsa_sign(longitude: float) -> int:
    """D9 sign index. The continuous form below reproduces the classical
    element-based starting rule (movable=self, fixed=9th, dual=5th)."""
    return int((longitude % 360.0) / NAVAMSA_SPAN) % 12


def shashtiamsha_sign(longitude: float) -> int:
    """D60 sign index, counting forward from the occupied sign."""
    lon = longitude % 360.0
    s = C.sign_of(lon)
    deg_in_sign = lon - s * 30.0
    part = int(deg_in_sign / SHASHTIAMSHA_SPAN)  # 0..59
    return (s + part) % 12


def shashtiamsha_part(longitude: float) -> int:
    """The 1..60 shashtiamsha number within the sign."""
    lon = longitude % 360.0
    s = C.sign_of(lon)
    return int((lon - s * 30.0) / SHASHTIAMSHA_SPAN) + 1


def varga_chart(chart, divisor: int) -> dict:
    """Return {body_name: sign_index} for the requested varga (9 or 60).

    Also includes the ascendant under the key ``"Ascendant"``.
    """
    if divisor == 9:
        fn = navamsa_sign
    elif divisor == 60:
        fn = shashtiamsha_sign
    elif divisor == 1:
        fn = C.sign_of
    else:
        raise ValueError(f"unsupported varga D{divisor}")

    out = {"Ascendant": fn(chart.ascendant_longitude)}
    for name, body in chart.bodies.items():
        out[name] = fn(body.longitude)
    return out

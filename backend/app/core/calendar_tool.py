"""Calendar Correction / True Samvatsara tool.

Shows the drift between sidereal luni-solar festival anchors (e.g. Vishu /
Mesha Sankranti, the Sun's entry into *sidereal* Aries) and the **true vernal
equinox** (the Sun's entry into *tropical* Aries). That gap is the ayanamsa
expressed in days (~24 days today) and it grows ~1 day per ~72 years as the
equinox precesses — the same drift that motivates the whole app.
"""
from __future__ import annotations

import swisseph as swe

from . import ephemeris as E
from .ayanamsa import resolve_ayanamsa_id


def _sun_long(jd: float, sidereal: bool, ayan_id: int) -> float:
    flags = E._BASE_FLAGS
    if sidereal:
        E.set_sidereal(ayan_id)
        flags |= swe.FLG_SIDEREAL
    xx, _ = swe.calc_ut(jd, swe.SUN, flags)
    return xx[0] % 360.0


def _f(jd: float, sidereal: bool, ayan_id: int) -> float:
    # Maps longitude to (-180, 180] so the 0°/360° boundary is a simple root.
    return ((_sun_long(jd, sidereal, ayan_id) + 180.0) % 360.0) - 180.0


def find_aries_ingress(year: int, start_month: int, start_day: int,
                       sidereal: bool, ayan_id: int, span_days: int = 12):
    """JD (UT) where the Sun crosses 0° in the requested frame, after the
    given start date."""
    jd0 = swe.julday(year, start_month, start_day, 0.0, swe.GREG_CAL)
    prev, fprev = jd0, _f(jd0, sidereal, ayan_id)
    for i in range(1, span_days * 2 + 1):
        cur = jd0 + i * 0.5
        fcur = _f(cur, sidereal, ayan_id)
        if fprev < 0 <= fcur:
            lo, hi = prev, cur
            for _ in range(45):  # bisect to ~second precision
                mid = (lo + hi) / 2
                if _f(mid, sidereal, ayan_id) < 0:
                    lo = mid
                else:
                    hi = mid
            return hi
        prev, fprev = cur, fcur
    return None


def _iso(jd: float) -> str:
    y, m, d, hour = swe.revjul(jd, swe.GREG_CAL)
    hh = int(hour)
    mm = int(round((hour - hh) * 60))
    if mm == 60:
        hh, mm = hh + 1, 0
    return f"{y:04d}-{m:02d}-{d:02d} {hh:02d}:{mm:02d} UT"


def calendar_correction(year: int, ayanamsa: str = "lahiri") -> dict:
    ayan_id = resolve_ayanamsa_id(ayanamsa)
    try:
        equinox = find_aries_ingress(year, 3, 16, sidereal=False, ayan_id=ayan_id)
        sankranti = find_aries_ingress(year, 4, 6, sidereal=True, ayan_id=ayan_id)
    except swe.Error:
        raise ValueError(
            f"Year {year} is outside the supported ephemeris range "
            f"(~3000 BCE to ~3000 CE).")
    drift_days = (sankranti - equinox) if (equinox and sankranti) else None
    ayan = E.ayanamsa_value(equinox, ayan_id) if equinox else None

    return {
        "year": year,
        "ayanamsa": ayanamsa,
        "ayanamsa_degrees": round(ayan, 3) if ayan is not None else None,
        "true_vernal_equinox": _iso(equinox) if equinox else None,
        "mesha_sankranti_vishu": _iso(sankranti) if sankranti else None,
        "drift_days": round(drift_days, 2) if drift_days is not None else None,
        "true_samvatsara_start": _iso(equinox) if equinox else None,
        "explanation": (
            f"In {year}, the true vernal equinox falls on "
            f"{_iso(equinox).split(' ')[0]}, but Vishu / Mesha Sankranti "
            f"(Sun entering sidereal Aries) falls on "
            f"{_iso(sankranti).split(' ')[0]} — a drift of "
            f"{drift_days:.1f} days, equal to the {ayan:.1f}° ayanamsa. "
            f"A 'True Samvatsara' anchored to the actual equinox would begin on "
            f"{_iso(equinox).split(' ')[0]}."
            if equinox and sankranti else "Could not resolve ingress dates."
        ),
    }


PRECESSION_DEG_PER_YEAR = 50.29 / 3600.0
SUN_DEG_PER_DAY = 0.98565  # mean solar motion near the equinox


def projected_drift(base_year: int, ayanamsa: str = "lahiri",
                    offsets=(0, 100, 500, 1000, 2000)) -> list:
    """Mesha Sankranti drift projected into the future to show solar festivals
    sliding through the seasons. Projection is analytical (precession is linear),
    so it works far beyond the ephemeris range; the Gregorian equinox is treated
    as ~fixed (that is what the Gregorian calendar is designed to hold)."""
    import datetime as _dt

    ayan_id = resolve_ayanamsa_id(ayanamsa)
    eq = find_aries_ingress(base_year, 3, 14, sidereal=False, ayan_id=ayan_id)
    base_ayan = E.ayanamsa_value(eq, ayan_id)
    ey, em, ed, _ = swe.revjul(eq, swe.GREG_CAL)
    base_eq = _dt.date(ey, em, ed)

    rows = []
    for off in offsets:
        ayan = base_ayan + off * PRECESSION_DEG_PER_YEAR
        drift = ayan / SUN_DEG_PER_DAY
        approx = base_eq + _dt.timedelta(days=drift)
        rows.append({
            "year": base_year + off,
            "ayanamsa_degrees": round(ayan, 2),
            "mesha_sankranti": "~" + approx.strftime("%b %d"),
            "drift_days": round(drift, 1),
            "projected": off != 0,
        })
    return rows

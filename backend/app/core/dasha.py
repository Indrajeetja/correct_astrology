"""Vimshottari Dasha / Bhukti timeline from the Moon's nakshatra."""
from __future__ import annotations

from dataclasses import dataclass, field

import swisseph as swe

from . import constants as C

DAYS_PER_YEAR = 365.2425  # Gregorian mean year for dasha date projection


@dataclass
class Period:
    lord: str
    start_jd: float
    end_jd: float
    start_date: str
    end_date: str
    sub_periods: list = field(default_factory=list)


def _jd_to_iso(jd: float) -> str:
    y, m, d, hour = swe.revjul(jd, swe.GREG_CAL)
    hh = int(hour)
    mm = int(round((hour - hh) * 60))
    if mm == 60:
        hh, mm = hh + 1, 0
    return f"{y:04d}-{m:02d}-{d:02d} {hh:02d}:{mm:02d}"


def _sequence_from(lord: str):
    """Return the 9-fold Vimshottari order starting at ``lord``."""
    order = [s for s, _ in C.VIMSHOTTARI_SEQUENCE]
    i = order.index(lord)
    return [C.VIMSHOTTARI_SEQUENCE[(i + k) % 9] for k in range(9)]


def compute_vimshottari(
    moon_longitude: float, birth_jd: float, num_mahadashas: int = 9,
) -> list:
    """Full Mahadasha list (each with Bhukti sub-periods).

    The first Mahadasha starts before birth; its remaining balance at birth is
    proportional to the untraversed part of the Moon's nakshatra.
    """
    nak_index, _, _ = C.nakshatra_of(moon_longitude)
    pos_in_nak = (moon_longitude % C.NAKSHATRA_SPAN) / C.NAKSHATRA_SPAN
    start_lord = C.nakshatra_dasha_lord(nak_index)

    seq = _sequence_from(start_lord)
    # First period's full length and the elapsed fraction at birth.
    first_lord, first_years = seq[0]
    elapsed_years = pos_in_nak * first_years
    cursor_jd = birth_jd - elapsed_years * DAYS_PER_YEAR  # true start of MD1

    periods: list[Period] = []
    for k in range(num_mahadashas):
        lord, years = seq[k % 9]
        md_start = cursor_jd
        md_end = md_start + years * DAYS_PER_YEAR
        period = Period(
            lord=lord,
            start_jd=md_start,
            end_jd=md_end,
            start_date=_jd_to_iso(md_start),
            end_date=_jd_to_iso(md_end),
        )
        # Bhuktis: same 9-fold order starting from the MD lord, each scaled by
        # (sub_years / 120) * md_years.
        bcursor = md_start
        for blord, byears in _sequence_from(lord):
            bspan = (byears / C.VIMSHOTTARI_TOTAL_YEARS) * years * DAYS_PER_YEAR
            bstart, bend = bcursor, bcursor + bspan
            period.sub_periods.append(Period(
                lord=blord,
                start_jd=bstart,
                end_jd=bend,
                start_date=_jd_to_iso(bstart),
                end_date=_jd_to_iso(bend),
            ))
            bcursor = bend
        periods.append(period)
        cursor_jd = md_end

    return periods


def current_period(periods: list, now_jd: float):
    """Return (mahadasha, bhukti) active at ``now_jd``, or (None, None)."""
    for md in periods:
        if md.start_jd <= now_jd < md.end_jd:
            for bh in md.sub_periods:
                if bh.start_jd <= now_jd < bh.end_jd:
                    return md, bh
            return md, None
    return None, None

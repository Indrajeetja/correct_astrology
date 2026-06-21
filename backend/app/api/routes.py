"""FastAPI routes for the Siddhanta Corrected engine (Phase 1 + early Phase 2)."""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone

import swisseph as swe
from fastapi import APIRouter, HTTPException

from ..core import constants as C
from ..core import dasha as D
from ..core import divisional as V
from ..core import ephemeris as E
from ..core.ayanamsa import current_age, drift_since_last_correction
from ..core.chart import BirthData, build_chart, house_sign_map, birth_from_request
from ..core import geocode
from ..core.correction import compute_correction
from ..core import vastu as V_vastu
from ..core import relatives as V_rel
from ..core.calendar_tool import calendar_correction, projected_drift
from ..reasoning import llm as reasoning_llm
from ..reasoning.orchestrator import build_report
from ..reasoning.report import to_markdown
from ..models.schemas import (
    BirthRequest, InterpretRequest, TwinsRequest,
    EarthLuckRequest, AscendantLuckRequest,
)

router = APIRouter()

DISCLAIMER = (
    "Astrology is not scientifically validated. This tool is for cultural, "
    "educational and entertainment exploration. The 'Corrected' model is a "
    "specific precession-based reinterpretation, distinct from mainstream "
    "Jyotish and not established science."
)


def _birth_from(req: BirthRequest) -> BirthData:
    # Geocodes `place` to lat/lon/timezone when those aren't supplied.
    return birth_from_request(req)


def _now_jd() -> float:
    n = datetime.now(timezone.utc)
    h = n.hour + n.minute / 60 + n.second / 3600
    return swe.julday(n.year, n.month, n.day, h, swe.GREG_CAL)


def _chart_dict(chart) -> dict:
    d = asdict(chart)
    d["ascendant_sign"] = chart.ascendant_sign
    d["house_sign_map"] = {
        h: C.SIGNS[s] for h, s in house_sign_map(chart.ascendant_sign_index).items()
    }
    return d


@router.get("/health")
def health():
    return {"status": "ok", "swe_version": swe.version, "disclaimer": DISCLAIMER}


@router.get("/geocode")
def geocode_place(q: str):
    """Resolve a place name to coordinates + timezone (offline, Google fallback)."""
    try:
        return geocode.resolve(q)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.get("/geocode/suggest")
def geocode_suggest(q: str, limit: int = 8):
    """Worldwide autocomplete suggestions for the place field."""
    return {"suggestions": geocode.suggest(q, limit=limit)}


@router.get("/age")
def age(ayanamsa: str = "lahiri"):
    """The current precessional Age (where the vernal equinox sits)."""
    try:
        a = current_age(_now_jd(), ayanamsa)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {
        "age": asdict(a),
        "drift": drift_since_last_correction(datetime.now(timezone.utc).year),
        "disclaimer": DISCLAIMER,
    }


@router.post("/chart")
def chart(req: BirthRequest):
    """D1 chart in both tropical and sidereal frames."""
    try:
        birth = _birth_from(req)
        sidereal = build_chart(birth, "sidereal", req.ayanamsa)
        tropical = build_chart(birth, "tropical", req.ayanamsa)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {
        "tropical": _chart_dict(tropical),
        "sidereal": _chart_dict(sidereal),
        "disclaimer": DISCLAIMER,
    }


@router.post("/correction")
def correction(req: BirthRequest):
    """The marquee Traditional-vs-Corrected diff for this birth."""
    try:
        birth = _birth_from(req)
        chart = build_chart(birth, "sidereal", req.ayanamsa)
    except ValueError as e:
        raise HTTPException(400, str(e))
    result = compute_correction(
        chart.julian_day_ut,
        current_year=req.local_datetime.year,
        ayanamsa_name=req.ayanamsa,
        chart=chart,
    )
    return {"correction": asdict(result), "disclaimer": DISCLAIMER}


@router.post("/divisional")
def divisional(req: BirthRequest):
    """D1 / D9 / D60 sign placements for every body + ascendant."""
    try:
        chart = build_chart(_birth_from(req), "sidereal", req.ayanamsa)
    except ValueError as e:
        raise HTTPException(400, str(e))

    def named(divisor):
        return {k: C.SIGNS[v] for k, v in V.varga_chart(chart, divisor).items()}

    return {
        "D1": named(1),
        "D9": named(9),
        "D60": named(60),
        "disclaimer": DISCLAIMER,
    }


@router.post("/twins")
def twins(req: TwinsRequest):
    """Twins mode: show that a small time delta flips D60 but not D1/Nakshatra."""
    tz, lat, lon, place = req.tz_name, req.latitude, req.longitude, req.place
    try:
        if tz is None or lat is None or lon is None:
            loc = geocode.resolve(place)
            tz = tz or loc["timezone"]; lat = lat or loc["latitude"]
            lon = lon or loc["longitude"]; place = place or loc["display"]
    except ValueError as e:
        raise HTTPException(400, str(e))
    common = dict(tz_name=tz, latitude=lat, longitude=lon, place=place)
    a = build_chart(BirthData(name=req.name_a, local_datetime=req.local_datetime_a,
                              **common), "sidereal", req.ayanamsa)
    b = build_chart(BirthData(name=req.name_b, local_datetime=req.local_datetime_b,
                              **common), "sidereal", req.ayanamsa)

    delta_seconds = abs((req.local_datetime_b - req.local_datetime_a).total_seconds())
    d60_a, d60_b = V.varga_chart(a, 60), V.varga_chart(b, 60)
    d1_a, d1_b = V.varga_chart(a, 1), V.varga_chart(b, 1)

    d60_diff = {k: [C.SIGNS[d60_a[k]], C.SIGNS[d60_b[k]]]
                for k in d60_a if d60_a[k] != d60_b[k]}
    d1_diff = {k: [C.SIGNS[d1_a[k]], C.SIGNS[d1_b[k]]]
               for k in d1_a if d1_a[k] != d1_b[k]}

    moon_a = a.bodies[C.MOON]
    moon_b = b.bodies[C.MOON]
    return {
        "delta_seconds": delta_seconds,
        "moon_nakshatra_shared": moon_a.nakshatra == moon_b.nakshatra,
        "moon_nakshatra": [moon_a.nakshatra, moon_b.nakshatra],
        "d1_ascendant_shared": a.ascendant_sign_index == b.ascendant_sign_index,
        "d1_differences": d1_diff,
        "d60_differences": d60_diff,
        "interpretation": (
            (
                f"A {delta_seconds:.0f}s difference left D1 and the Moon's "
                f"nakshatra identical but changed {len(d60_diff)} D60 "
                f"placement(s) — the app's explanation for why twins diverge."
            ) if d60_diff else (
                f"This {delta_seconds:.0f}s gap did not straddle a D60 (½°) "
                f"boundary, so D1, Nakshatra and D60 all match. D60 flips only "
                f"when the gap crosses a half-degree cusp; nudge the times to "
                f"see the divergence that distinguishes twins."
            )
        ),
        "disclaimer": DISCLAIMER,
    }


@router.get("/interpret/status")
def interpret_status():
    """Whether Claude synthesis is available (key configured)."""
    return {"llm_available": reasoning_llm.available(),
            "model": reasoning_llm.MODEL}


@router.post("/interpret")
def interpret(req: InterpretRequest):
    """Full rule-based + LLM-orchestrated interpretation report.

    Pipeline: deterministic facts -> rule engine -> knowledge retrieval ->
    Claude synthesis (or rule-based fallback) -> sectioned report. Grounded and
    explainable: every section carries the findings that produced it.
    """
    try:
        chart = build_chart(_birth_from(req), "sidereal", req.ayanamsa)
    except ValueError as e:
        raise HTTPException(400, str(e))

    correction = compute_correction(
        chart.julian_day_ut, current_year=req.local_datetime.year,
        ayanamsa_name=req.ayanamsa, chart=chart,
    )
    moon = chart.bodies[C.MOON]
    periods = D.compute_vimshottari(moon.longitude, chart.julian_day_ut)
    now_jd = _now_jd()
    md, bh = D.current_period(periods, now_jd)

    report = build_report(
        chart=chart, correction=correction, periods=periods,
        current_md_bh=(md.lord if md else None, bh.lord if bh else None),
        birth=chart.birth, now_jd=now_jd,
        sections=req.sections, traditions=req.traditions, use_llm=req.use_llm,
    )

    if req.format == "markdown":
        from fastapi.responses import PlainTextResponse
        return PlainTextResponse(to_markdown(report))
    report["disclaimer"] = report.get("disclaimer", "") + " " + DISCLAIMER
    return {"report": report}


@router.post("/dasha")
def dasha(req: BirthRequest):
    """Vimshottari Mahadasha/Bhukti timeline with current period highlighted."""
    try:
        chart = build_chart(_birth_from(req), "sidereal", req.ayanamsa)
    except ValueError as e:
        raise HTTPException(400, str(e))
    moon = chart.bodies[C.MOON]
    periods = D.compute_vimshottari(moon.longitude, chart.julian_day_ut)
    now_jd = _now_jd()
    md, bh = D.current_period(periods, now_jd)
    return {
        "moon_nakshatra": moon.nakshatra,
        "periods": [asdict(p) for p in periods],
        "current": {
            "mahadasha": md.lord if md else None,
            "bhukti": bh.lord if bh else None,
        },
        "disclaimer": DISCLAIMER,
    }


# --- Phase 3: The Three Lucks ------------------------------------------------
@router.post("/earth-luck")
def earth_luck(req: EarthLuckRequest):
    """Earth Luck: Vastu Purusha Mandala + 64-nadi overlay + floor-plan audit."""
    nadi = V_vastu.birth_nadi_cell(req.local_datetime)
    plan = V_vastu.evaluate_floor_plan(req.floor_plan, nadi["direction"])
    return {
        "birth_nadi_cell": nadi,
        "mandala": V_vastu.mandala(),
        "floor_plan": plan,
        "skdg_reference": V_vastu.SKDG_REFERENCE,
        "disclaimer": DISCLAIMER,
    }


@router.post("/ascendant-luck")
def ascendant_luck_route(req: AscendantLuckRequest):
    """Ascendant Luck: child vs parents' 5th-house resonance."""
    try:
        child = build_chart(_birth_from(req.child), "sidereal", req.child.ayanamsa)
        parents = [build_chart(_birth_from(p), "sidereal", p.ayanamsa)
                   for p in req.parents]
    except ValueError as e:
        raise HTTPException(400, str(e))
    result = V_rel.ascendant_luck(child, parents)
    result["disclaimer"] = DISCLAIMER
    return result


@router.get("/calendar-correction")
def calendar_correction_route(year: int = 2026, ayanamsa: str = "lahiri"):
    """Calendar Correction / True Samvatsara + projected festival drift."""
    try:
        result = calendar_correction(year, ayanamsa)
        result["projected_drift"] = projected_drift(year, ayanamsa)
    except ValueError as e:
        raise HTTPException(400, str(e))
    result["disclaimer"] = DISCLAIMER
    return result

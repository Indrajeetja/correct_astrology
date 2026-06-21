"""Divisional-chart and Twins tests: D60 is time-sensitive, D1/Nakshatra are not."""
from datetime import datetime, timedelta

from app.core import divisional as V
from app.core.chart import BirthData, build_chart


def test_navamsa_starting_signs():
    # Movable sign starts at itself, fixed at 9th, dual at 5th.
    assert V.navamsa_sign(0.0) == 0      # Aries 0 -> Aries
    assert V.navamsa_sign(30.0) == 9     # Taurus 0 -> Capricorn (9th)
    assert V.navamsa_sign(60.0) == 6     # Gemini 0 -> Libra (5th)
    assert V.navamsa_sign(90.0) == 3     # Cancer 0 -> Cancer


def test_shashtiamsha_flips_at_half_degree_boundary():
    # Two longitudes inside the same sign but across a 0.5° D60 boundary.
    assert V.shashtiamsha_sign(10.4) != V.shashtiamsha_sign(10.6)
    # ...while their D1 sign is identical.
    from app.core import constants as C
    assert C.sign_of(10.4) == C.sign_of(10.6)


def _scan_for_30s_d60_flip():
    """Find a birth moment where +30s flips an ascendant D60 but not D1 sign
    nor the Moon's nakshatra. Such windows are dense (one every few minutes),
    so a short scan reliably finds one."""
    common = dict(tz_name="Asia/Kolkata", latitude=19.0760, longitude=72.8777)
    base = datetime(1990, 8, 15, 7, 0, 0)
    for step in range(0, 240):  # up to 2 hours, 30s steps
        t0 = base + timedelta(seconds=30 * step)
        t1 = t0 + timedelta(seconds=30)
        a = build_chart(BirthData("A", t0, **common), "sidereal", "lahiri")
        b = build_chart(BirthData("B", t1, **common), "sidereal", "lahiri")
        d60a, d60b = V.varga_chart(a, 60), V.varga_chart(b, 60)
        same_d1 = a.ascendant_sign_index == b.ascendant_sign_index
        same_nak = a.bodies["Moon"].nakshatra == b.bodies["Moon"].nakshatra
        if d60a != d60b and same_d1 and same_nak:
            return t0, d60a, d60b
    return None


def test_30s_delta_flips_d60_but_not_nakshatra_or_d1():
    found = _scan_for_30s_d60_flip()
    assert found is not None, "no 30s D60 flip found in scan window"
    _, d60a, d60b = found
    diffs = [k for k in d60a if d60a[k] != d60b[k]]
    assert len(diffs) >= 1

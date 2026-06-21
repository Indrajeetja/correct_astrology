"""Accuracy tests against independently-known astronomical facts."""
import swisseph as swe

from app.core import ephemeris as E
from app.core.chart import BirthData, build_chart
from datetime import datetime


def test_sun_at_vernal_equinox_is_zero_tropical():
    # 2025 vernal equinox: 2025-03-20 09:01 UTC. Sun's tropical longitude is
    # 0° by definition of the equinox.
    jd = swe.julday(2025, 3, 20, 9 + 1 / 60.0, swe.GREG_CAL)
    pos = E.planet_positions(jd, sidereal=False, ayanamsa_id=1)
    sun = pos["Sun"].longitude
    assert min(sun, 360 - sun) < 0.05, sun


def test_lahiri_ayanamsa_reference_epochs():
    # Published Lahiri values: ~23.85° at J2000, ~24.21° at 2025.
    j2000 = E.ayanamsa_value(swe.julday(2000, 1, 1, 12, swe.GREG_CAL), 1)
    y2025 = E.ayanamsa_value(swe.julday(2025, 1, 1, 0, swe.GREG_CAL), 1)
    assert abs(j2000 - 23.85) < 0.05, j2000
    assert abs(y2025 - 24.21) < 0.05, y2025


def test_ketu_opposite_rahu():
    jd = swe.julday(1990, 8, 15, 2.25, swe.GREG_CAL)
    pos = E.planet_positions(jd, sidereal=True, ayanamsa_id=1)
    diff = (pos["Ketu"].longitude - pos["Rahu"].longitude) % 360
    assert abs(diff - 180.0) < 1e-6


def test_sidereal_equals_tropical_minus_ayanamsa():
    jd = swe.julday(1990, 8, 15, 2.25, swe.GREG_CAL)
    trop = E.planet_positions(jd, sidereal=False, ayanamsa_id=1)["Jupiter"].longitude
    sid = E.planet_positions(jd, sidereal=True, ayanamsa_id=1)["Jupiter"].longitude
    ayan = E.ayanamsa_value(jd, 1)
    # SE applies the ayanamsa on the true-of-date ecliptic, so the identity
    # holds only to ~arcsecond level, not to the last digit.
    assert abs(((trop - ayan) % 360) - sid) < 0.02


def test_timezone_conversion_matches_known_utc():
    # 1990-08-15 07:45:30 IST (+05:30) == 02:15:30 UTC.
    jd = E.to_julian_day_ut(datetime(1990, 8, 15, 7, 45, 30), "Asia/Kolkata")
    expected = swe.julday(1990, 8, 15, 2 + 15 / 60 + 30 / 3600, swe.GREG_CAL)
    assert abs(jd - expected) < 1e-7


def test_whole_sign_house_consistency():
    birth = BirthData("T", datetime(1990, 8, 15, 7, 45, 30), "Asia/Kolkata",
                      19.0760, 72.8777, "Mumbai")
    chart = build_chart(birth, "sidereal", "lahiri")
    asc_sign = chart.ascendant_sign_index
    for body in chart.bodies.values():
        assert body.house == (body.sign_index - asc_sign) % 12 + 1

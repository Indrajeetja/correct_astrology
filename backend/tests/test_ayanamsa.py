"""Precession / Age / corrected-anchor tests."""
import swisseph as swe

from app.core import ayanamsa as A


def test_equinox_currently_in_pisces_heading_to_aquarius():
    jd = swe.julday(2026, 6, 20, 12, swe.GREG_CAL)
    age = A.current_age(jd, "lahiri")
    assert age.sign_name == "Pisces"
    assert age.ruling_planet == "Jupiter"
    assert age.next_sign_name == "Aquarius"
    assert age.next_ruling_planet == "Saturn"
    assert 0 < age.percent_through_sign <= 100


def test_corrected_alias_resolves_to_a_real_sidereal_mode():
    assert A.resolve_ayanamsa_id("corrected") == A.E.AYANAMSA_IDS["lahiri"]


def test_unknown_ayanamsa_raises():
    try:
        A.resolve_ayanamsa_id("nonsense")
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_equinox_sidereal_longitude_formula():
    # sidereal long of the vernal point = 360 - ayanamsa
    assert abs(A.equinox_sidereal_longitude(24.0) - 336.0) < 1e-9


def test_drift_since_500ce_is_about_21_degrees_today():
    d = A.drift_since_last_correction(2026)
    assert abs(d["drift_degrees"] - 21.3) < 0.5, d
    assert abs(d["years_per_age"] - 2147) < 5
    assert abs(d["full_cycle_years"] - 25772) < 50

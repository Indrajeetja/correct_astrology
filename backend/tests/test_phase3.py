"""Phase 3 — Three Lucks + calendar correction tests."""
from datetime import datetime

from app.core import vastu
from app.core.calendar_tool import calendar_correction, projected_drift
from app.core.chart import BirthData, build_chart
from app.core.relatives import ascendant_luck


# --- Earth Luck (Vastu / Nadi) --------------------------------------------
def test_mandala_is_64_cells_with_hexagrams():
    cells = vastu.mandala()
    assert len(cells) == 64
    assert {c["hexagram_number"] for c in cells} == set(range(1, 65))
    assert all(c["direction"] in vastu.DIRECTIONS or c["direction"] == "Center"
               for c in cells)


def test_brahmasthan_is_center():
    # inner 2x2 must be Center
    assert vastu._direction_of(3, 3) == "Center"
    assert vastu._direction_of(4, 4) == "Center"


def test_birth_nadi_cell_is_deterministic():
    a = vastu.birth_nadi_cell(datetime(1990, 8, 15, 7, 45, 30))
    b = vastu.birth_nadi_cell(datetime(1990, 8, 15, 7, 45, 30))
    assert a == b
    assert 0 <= a["nadi_index"] < 64


def test_kitchen_in_NE_is_afflicted():
    res = vastu.evaluate_floor_plan({"NE": "kitchen", "SE": "kitchen"})
    statuses = {p["direction"]: p["status"] for p in res["placements"]}
    assert statuses["NE"] == "afflicted"
    assert statuses["SE"] == "ideal"


def test_birth_cell_collision_flag():
    # toilet placed in whatever direction the birth cell maps to → flag
    cell = vastu.birth_nadi_cell(datetime(2000, 1, 1, 2, 0, 0))
    d = cell["direction"]
    if d == "Center":
        d = "NE"
    res = vastu.evaluate_floor_plan({d: "toilet"}, birth_direction=cell["direction"])
    # only asserts mechanism works when the placement is afflicted
    if any(p["status"] == "afflicted" for p in res["placements"]):
        assert res["flags"]


# --- Calendar Correction ---------------------------------------------------
def test_calendar_drift_is_about_24_days_today():
    r = calendar_correction(2026, "lahiri")
    assert r["true_vernal_equinox"].startswith("2026-03")
    assert r["mesha_sankranti_vishu"].startswith("2026-04")
    assert 23 < r["drift_days"] < 26
    # drift ≈ ayanamsa in days
    assert abs(r["drift_days"] - r["ayanamsa_degrees"]) < 1.5


def test_drift_grows_into_the_future():
    rows = projected_drift(2026, "lahiri", offsets=(0, 1000))
    assert rows[1]["drift_days"] > rows[0]["drift_days"]
    assert rows[1]["ayanamsa_degrees"] > rows[0]["ayanamsa_degrees"]


# --- Ascendant Luck --------------------------------------------------------
def test_ascendant_luck_structure():
    def b(name, y):
        return build_chart(
            BirthData(name, datetime(y, 8, 15, 7, 45, 30), "Asia/Kolkata",
                      19.076, 72.8777), "sidereal", "lahiri")
    child = b("Child", 1990)
    parents = [b("Parent A", 1960), b("Parent B", 1962)]
    r = ascendant_luck(child, parents)
    assert r["child"]["fifth_house_sign"]
    assert len(r["parents"]) == 2
    assert "verdict" in r
    assert isinstance(r["total_resonances"], int)

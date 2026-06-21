"""Earth Luck — Vastu Purusha Mandala + Nadi-of-the-day overlay.

Implements the 8×8 = 64-pada Manduka mandala, maps each cell to one of the 64
I Ching hexagrams (the Xuan Kong Da Gua / Flying-Star lineage the spec asks to
reference), and maps a birth's time-of-day onto the 64 "nadi" divisions of the
day → a mandala cell → a compass direction. A simple floor-plan (direction →
room function) is then checked against classical Vastu placement rules, and the
birth's nadi cell is flagged if it falls over an afflicted room (toilet/kitchen).
"""
from __future__ import annotations

import math

GRID = 8  # 8x8 = 64 padas (Manduka mandala)

# King Wen sequence — short hexagram names, indexed 0..63 (hexagram = index+1).
HEXAGRAMS = (
    "Qian (Creative)", "Kun (Receptive)", "Zhun (Difficulty)", "Meng (Folly)",
    "Xu (Waiting)", "Song (Conflict)", "Shi (Army)", "Bi (Union)",
    "Xiao Chu (Small Taming)", "Lu (Treading)", "Tai (Peace)", "Pi (Standstill)",
    "Tong Ren (Fellowship)", "Da You (Great Possession)", "Qian (Modesty)",
    "Yu (Enthusiasm)", "Sui (Following)", "Gu (Decay)", "Lin (Approach)",
    "Guan (Contemplation)", "Shi He (Biting Through)", "Bi (Grace)",
    "Bo (Splitting Apart)", "Fu (Return)", "Wu Wang (Innocence)",
    "Da Chu (Great Taming)", "Yi (Nourishment)", "Da Guo (Great Exceeding)",
    "Kan (Abysmal)", "Li (Clinging)", "Xian (Influence)", "Heng (Duration)",
    "Dun (Retreat)", "Da Zhuang (Great Power)", "Jin (Progress)",
    "Ming Yi (Darkening)", "Jia Ren (Family)", "Kui (Opposition)",
    "Jian (Obstruction)", "Xie (Deliverance)", "Sun (Decrease)", "Yi (Increase)",
    "Guai (Breakthrough)", "Gou (Coming to Meet)", "Cui (Gathering)",
    "Sheng (Pushing Upward)", "Kun (Oppression)", "Jing (Well)",
    "Ge (Revolution)", "Ding (Cauldron)", "Zhen (Arousing)", "Gen (Keeping Still)",
    "Jian (Development)", "Gui Mei (Marrying Maiden)", "Feng (Abundance)",
    "Lu (Wanderer)", "Xun (Gentle)", "Dui (Joyous)", "Huan (Dispersion)",
    "Jie (Limitation)", "Zhong Fu (Inner Truth)", "Xiao Guo (Small Exceeding)",
    "Ji Ji (After Completion)", "Wei Ji (Before Completion)",
)

DIRECTIONS = ("E", "NE", "N", "NW", "W", "SW", "S", "SE")

# Classical Vastu placement: each room function's ideal / avoid directions.
VASTU_RULES = {
    "kitchen":  {"ideal": {"SE"}, "ok": {"NW"}, "avoid": {"NE", "N", "E", "Center"}},
    "toilet":   {"ideal": {"NW", "W"}, "ok": {"S"}, "avoid": {"NE", "SE", "E", "Center"}},
    "pooja":    {"ideal": {"NE"}, "ok": {"E", "N"}, "avoid": {"S", "SW", "Center"}},
    "bedroom":  {"ideal": {"SW"}, "ok": {"S", "W"}, "avoid": {"NE", "SE"}},
    "entrance": {"ideal": {"N", "E", "NE"}, "ok": {"W"}, "avoid": {"SW", "S"}},
    "water":    {"ideal": {"NE", "N"}, "ok": {"E"}, "avoid": {"SE", "SW"}},
    "living":   {"ideal": {"N", "E", "NE"}, "ok": {"W", "Center"}, "avoid": set()},
    "study":    {"ideal": {"NE", "E", "N", "W"}, "ok": {"NW"}, "avoid": {"S"}},
    "store":    {"ideal": {"SW", "NW"}, "ok": {"S", "W"}, "avoid": {"NE"}},
}

SKDG_REFERENCE = (
    "Xuan Kong Da Gua (SKDG) is a Flying-Star date-selection lineage that maps "
    "the 64 I Ching hexagrams onto space and time to choose auspicious moments "
    "and orientations. This panel overlays that 64-fold logic onto the Vedic "
    "Vastu Purusha Mandala: the same 8×8 grid carries both the Vastu padas "
    "(with their presiding devatas/directions) and the 64 hexagrams, so an "
    "'Earth Luck' reading can be cross-referenced between the two systems. "
    "Treat this as a comparative-symbolism overlay, not established science."
)


def _direction_of(r: int, c: int) -> str:
    """Compass direction of cell (row r from top, col c) in the 8×8 grid."""
    if r in (3, 4) and c in (3, 4):
        return "Center"  # Brahmasthan
    dx = c - 3.5
    dy = 3.5 - r  # north is up
    ang = math.degrees(math.atan2(dy, dx)) % 360.0
    return DIRECTIONS[int((ang + 22.5) % 360 // 45)]


def mandala() -> list:
    """Full 64-cell mandala: index, row, col, direction, hexagram."""
    cells = []
    for i in range(GRID * GRID):
        r, c = divmod(i, GRID)
        cells.append({
            "index": i, "row": r, "col": c,
            "direction": _direction_of(r, c),
            "hexagram_number": i + 1,
            "hexagram": HEXAGRAMS[i],
        })
    return cells


def birth_nadi_cell(local_dt) -> dict:
    """Map a birth's time-of-day onto one of the 64 nadi divisions → a cell."""
    frac = (local_dt.hour + local_dt.minute / 60 + local_dt.second / 3600) / 24.0
    idx = min(int(frac * 64), 63)
    r, c = divmod(idx, GRID)
    return {
        "nadi_index": idx,
        "of": 64,
        "direction": _direction_of(r, c),
        "hexagram_number": idx + 1,
        "hexagram": HEXAGRAMS[idx],
    }


def evaluate_floor_plan(plan: dict, birth_direction: str | None = None) -> dict:
    """Check a {direction: function} plan against Vastu rules; flag afflictions
    and any collision with the birth nadi cell's direction."""
    placements = []
    afflicted_dirs = set()
    for direction, func in plan.items():
        direction = direction.strip().upper() if direction.lower() != "center" else "Center"
        func = func.strip().lower()
        rule = VASTU_RULES.get(func)
        if not rule:
            status, note = "unknown", f"No rule for '{func}'."
        elif direction in rule["ideal"]:
            status, note = "ideal", f"{func.title()} is well placed in {direction}."
        elif direction in rule["avoid"]:
            status = "afflicted"
            note = f"{func.title()} in {direction} is a Vastu dosha (afflicted)."
            afflicted_dirs.add(direction)
        else:
            status, note = "acceptable", f"{func.title()} in {direction} is acceptable."
        placements.append({"direction": direction, "function": func,
                           "status": status, "note": note})

    flags = []
    if birth_direction and birth_direction in afflicted_dirs:
        bad = next(p["function"] for p in placements
                   if p["direction"] == birth_direction and p["status"] == "afflicted")
        flags.append(
            f"Your birth nadi cell falls in the {birth_direction}, which holds an "
            f"afflicted {bad} — classically read as your 'earth energy point' "
            f"sitting over a {bad}.")
    return {"placements": placements, "afflicted_directions": sorted(afflicted_dirs),
            "flags": flags}

"""Ascendant Luck — the fortune inherited through lineage.

Reads a child's chart alongside the parents' charts, focusing on each chart's
5th house (progeny, creativity, purva-punya / inherited merit) and Jupiter
(putra-karaka), then surfaces resonances between them — a matchmaking-style
comparison applied to the parent→child axis.
"""
from __future__ import annotations

from . import constants as C


def chart_summary(chart) -> dict:
    asc = chart.ascendant_sign_index
    fifth_sign = (asc + 4) % 12
    fifth_lord = C.lord_of_sign(fifth_sign)
    in_fifth = [n for n, b in chart.bodies.items() if b.house == 5]
    jup = chart.bodies[C.JUPITER]
    return {
        "name": chart.birth.name,
        "ascendant": C.SIGNS[asc],
        "ascendant_index": asc,
        "moon_sign": chart.bodies[C.MOON].sign,
        "fifth_house_sign": C.SIGNS[fifth_sign],
        "fifth_house_sign_index": fifth_sign,
        "fifth_lord": fifth_lord,
        "fifth_lord_house": chart.bodies[fifth_lord].house,
        "planets_in_fifth": in_fifth,
        "jupiter_sign": jup.sign,
        "jupiter_house": jup.house,
    }


def ascendant_luck(child_chart, parent_charts: list) -> dict:
    child = chart_summary(child_chart)
    parents = []
    for pc in parent_charts:
        ps = chart_summary(pc)
        resonances = []
        # Child's lagna echoed in a parent's 5th (lineage carrying the self forward)
        if ps["fifth_house_sign_index"] == child["ascendant_index"]:
            resonances.append(
                f"{ps['name']}'s 5th house sign ({ps['fifth_house_sign']}) matches "
                f"the child's ascendant — a strong lineage resonance.")
        # Shared 5th-house sign (shared creative/progeny axis)
        if ps["fifth_house_sign"] == child["fifth_house_sign"]:
            resonances.append(
                f"{ps['name']} and the child share the 5th-house sign "
                f"{child['fifth_house_sign']}.")
        # Shared 5th lord
        if ps["fifth_lord"] == child["fifth_lord"]:
            resonances.append(
                f"Both share the 5th lord {child['fifth_lord']}.")
        # Jupiter (putra-karaka) in the same sign
        if ps["jupiter_sign"] == child["jupiter_sign"]:
            resonances.append(
                f"Jupiter (putra-karaka) sits in {child['jupiter_sign']} for both — "
                f"a benefic lineage thread.")
        parents.append({"summary": ps, "resonances": resonances,
                        "resonance_count": len(resonances)})

    total = sum(p["resonance_count"] for p in parents)
    verdict = ("Strong inherited (ascendant) luck signals." if total >= 3 else
               "Moderate lineage resonance." if total >= 1 else
               "Few direct 5th-house resonances; lineage luck is more independent.")
    return {"child": child, "parents": parents,
            "total_resonances": total, "verdict": verdict}

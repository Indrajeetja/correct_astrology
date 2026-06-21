"""Deterministic fact extraction — the explainable substrate.

Every interpretive claim the system makes must trace back to a Fact produced
here. Facts are plain, verifiable statements derived from the ephemeris-backed
chart, the correction engine, and the dasha timeline — no astrology *opinion*
lives here, only structured observations the rule layer reasons over.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..core import constants as C

# Exaltation sign per planet (debilitation is the opposite sign).
_EXALT = {
    C.SUN: 0, C.MOON: 1, C.MARS: 9, C.MERCURY: 5,
    C.JUPITER: 3, C.VENUS: 11, C.SATURN: 6,
}

# Which houses speak to which life area (whole-sign, from the lagna).
LIFE_AREA_HOUSES = {
    "personality": (1,),
    "relationships": (7, 5, 2),
    "career": (10, 6, 2),
    "finance": (2, 11, 5),
    "challenges": (6, 8, 12),
}


@dataclass
class Fact:
    id: str
    category: str          # one of LIFE_AREA_HOUSES keys, or "timing"/"meta"
    statement: str         # plain-language, verifiable
    tags: tuple            # for knowledge retrieval (planets, signs, houses…)
    data: dict = field(default_factory=dict)


def _dignity(planet: str, sign_index: int) -> str:
    if planet in _EXALT:
        if sign_index == _EXALT[planet]:
            return "exalted"
        if sign_index == (_EXALT[planet] + 6) % 12:
            return "debilitated"
    if C.lord_of_sign(sign_index) == planet:
        return "own sign"
    return "neutral"


def extract_facts(chart, correction=None, dasha_current=None) -> list:
    """Build the full Fact list for a (sidereal) chart.

    ``correction`` is a CorrectionResult; ``dasha_current`` is (md_lord, bh_lord).
    """
    facts: list[Fact] = []
    asc_sign = chart.ascendant_sign_index
    house_sign = {h: (asc_sign + h - 1) % 12 for h in range(1, 13)}

    # --- Lagna --------------------------------------------------------------
    lagna_lord = C.lord_of_sign(asc_sign)
    lord_body = chart.bodies.get(lagna_lord)
    facts.append(Fact(
        id="lagna",
        category="personality",
        statement=(
            f"Ascendant is {C.SIGNS[asc_sign]}, ruled by {lagna_lord}"
            + (f", placed in house {lord_body.house} ({C.SIGNS[lord_body.sign_index]})."
               if lord_body else ".")
        ),
        tags=(C.SIGNS[asc_sign], lagna_lord, "lagna", "house1"),
        data={"sign": C.SIGNS[asc_sign], "lord": lagna_lord,
              "lord_house": lord_body.house if lord_body else None},
    ))

    # --- Luminaries ---------------------------------------------------------
    moon = chart.bodies[C.MOON]
    facts.append(Fact(
        id="moon", category="personality",
        statement=(f"Moon (mind/manas) in {moon.sign}, house {moon.house}, "
                   f"nakshatra {moon.nakshatra} pada {moon.pada}."),
        tags=(C.MOON, moon.sign, moon.nakshatra, f"house{moon.house}"),
        data={"sign": moon.sign, "house": moon.house, "nakshatra": moon.nakshatra},
    ))
    sun = chart.bodies[C.SUN]
    facts.append(Fact(
        id="sun", category="personality",
        statement=f"Sun (soul/atma) in {sun.sign}, house {sun.house}.",
        tags=(C.SUN, sun.sign, f"house{sun.house}"),
        data={"sign": sun.sign, "house": sun.house},
    ))

    # --- Every graha: placement + dignity + life-area tagging --------------
    for name in C.PLANETS:
        body = chart.bodies[name]
        dig = _dignity(name, body.sign_index)
        # categorise by which life-area house it sits in
        cats = [area for area, houses in LIFE_AREA_HOUSES.items()
                if body.house in houses] or ["personality"]
        for cat in cats:
            facts.append(Fact(
                id=f"{name.lower()}_{cat}",
                category=cat,
                statement=(f"{name} occupies house {body.house} ({body.sign})"
                           + (f", {dig}" if dig != "neutral" else "")
                           + (" (retrograde)" if body.retrograde else "") + "."),
                tags=(name, body.sign, f"house{body.house}",
                      dig if dig != "neutral" else "placement"),
                data={"planet": name, "house": body.house, "sign": body.sign,
                      "dignity": dig, "retrograde": body.retrograde},
            ))

    # --- House lords for each life area (whole-sign) ------------------------
    for area, houses in LIFE_AREA_HOUSES.items():
        for h in houses:
            lord = C.lord_of_sign(house_sign[h])
            lb = chart.bodies.get(lord)
            facts.append(Fact(
                id=f"lord_h{h}_{area}",
                category=area,
                statement=(f"Lord of house {h} ({C.HOUSE_THEMES[h].split(',')[0]}) "
                           f"is {lord}"
                           + (f", placed in house {lb.house}." if lb else ".")),
                tags=(lord, f"house{h}", area),
                data={"house": h, "lord": lord,
                      "lord_house": lb.house if lb else None},
            ))

    # --- A few classical yogas ---------------------------------------------
    facts.extend(_yoga_facts(chart))

    # --- Dasha timing -------------------------------------------------------
    if dasha_current:
        md, bh = dasha_current
        facts.append(Fact(
            id="dasha_now", category="timing",
            statement=(f"Current Vimshottari period: {md} Mahadasha"
                       + (f" / {bh} Bhukti." if bh else ".")),
            tags=(md or "", bh or "", "dasha", "timing"),
            data={"mahadasha": md, "bhukti": bh},
        ))

    # --- Correction-engine context (the app's signature) -------------------
    if correction is not None:
        m = correction.moksha
        facts.append(Fact(
            id="correction_moksha", category="meta",
            statement=(f"Under precession correction, the moksha (liberation) "
                       f"significator shifts {m['traditional_karaka']} → "
                       f"{m['corrected_karaka']} (12th house "
                       f"{m['traditional_sign']} → {m['corrected_sign']})."),
            tags=(m["traditional_karaka"], m["corrected_karaka"], "moksha",
                  "correction"),
            data=m,
        ))

    return facts


def _yoga_facts(chart) -> list:
    out: list[Fact] = []
    moon = chart.bodies[C.MOON]
    jup = chart.bodies[C.JUPITER]
    # Gajakesari: Jupiter in a kendra (1/4/7/10) FROM the Moon.
    rel = (jup.house - moon.house) % 12 + 1
    if rel in (1, 4, 7, 10):
        out.append(Fact(
            id="yoga_gajakesari", category="personality",
            statement=("Gajakesari Yoga: Jupiter is in a kendra from the Moon — "
                       "classically a marker of wisdom, repute and resilience."),
            tags=(C.JUPITER, C.MOON, "yoga", "gajakesari"),
            data={"yoga": "Gajakesari"},
        ))
    # Chandra-Mangala: Moon and Mars conjunct (same house) — wealth drive.
    mars = chart.bodies[C.MARS]
    if mars.house == moon.house:
        out.append(Fact(
            id="yoga_chandramangala", category="finance",
            statement=("Chandra-Mangala Yoga: Moon and Mars together — "
                       "associated with enterprise and money-making drive."),
            tags=(C.MOON, C.MARS, "yoga", "wealth"),
            data={"yoga": "Chandra-Mangala"},
        ))
    return out

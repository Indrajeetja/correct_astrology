"""Forward-chaining rule engine.

Rules turn Facts into Findings — weighted interpretive statements that each
carry the ids of the facts that fired them. This is what makes the system
explainable WITHOUT the LLM: every Finding has provenance, and the LLM later
only *narrates* findings, it never invents them.

Each rule is tagged with its source tradition so a report can be filtered to,
say, Vedic + KP only. Rules are intentionally transparent Python predicates —
swap in `experta`/`durable_rules` later if a true RETE engine is wanted.
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field

from ..core import constants as C


@dataclass
class Finding:
    id: str
    category: str
    statement: str
    evidence: list          # fact ids supporting this finding
    confidence: float       # 0..1
    tradition: str          # Vedic | KP | Nadi | Lal Kitab | Numerology
    tags: tuple = ()


class FactIndex:
    """Cheap lookups over a fact list for rule predicates."""

    def __init__(self, facts):
        self.facts = facts
        self.by_id = {f.id: f for f in facts}
        self.planet_house, self.planet_dignity, self.planet_sign = {}, {}, {}
        self.planet_retro = {}
        self.house_lord_house = {}   # house number -> lord's house
        self.dasha = None
        for f in facts:
            d = f.data
            if d.get("planet") and d.get("house"):
                self.planet_house[d["planet"]] = d["house"]
                self.planet_dignity[d["planet"]] = d.get("dignity", "neutral")
                self.planet_sign[d["planet"]] = d.get("sign")
                self.planet_retro[d["planet"]] = d.get("retrograde", False)
            if f.id.startswith("lord_h") and d.get("house"):
                self.house_lord_house[d["house"]] = d
            if f.id == "dasha_now":
                self.dasha = d


# --------------------------------------------------------------------------- #
# Rule set. Each rule is fn(idx, birth) -> list[Finding].
# --------------------------------------------------------------------------- #

_BENEFICS = {C.JUPITER, C.VENUS, C.MERCURY, C.MOON}
_MALEFICS = {C.SATURN, C.MARS, C.SUN, C.RAHU, C.KETU}


def _r_lagna_lord(idx, birth):
    f = idx.by_id.get("lagna")
    if not f or f.data.get("lord_house") is None:
        return []
    lord, lh = f.data["lord"], f.data["lord_house"]
    strong = lh in (1, 4, 5, 7, 9, 10)
    return [Finding(
        "lagna_lord_placement", "personality",
        (f"With the chart ruler {lord} in house {lh}, the native's drive and "
         f"self-expression channel strongly through that house's affairs."
         + (" Placement in an angle/trine lends stability and prominence."
            if strong else " This is a more inward or effortful placement.")),
        ["lagna"], 0.7 if strong else 0.55, "Vedic", (lord, f"house{lh}"))]


def _r_dignities(idx, birth):
    out = []
    for p, dig in idx.planet_dignity.items():
        if dig == "exalted":
            out.append(Finding(
                f"exalt_{p}", "personality",
                f"{p} is exalted — its natural significations express at full strength.",
                [f"{p.lower()}_personality", f"{p.lower()}_career",
                 f"{p.lower()}_finance"], 0.75, "Vedic", (p, "exalted")))
        elif dig == "debilitated":
            out.append(Finding(
                f"debil_{p}", "challenges",
                f"{p} is debilitated — its themes need conscious effort; a recurring "
                f"growth edge until matured (Neecha-bhanga can offset this).",
                [f"{p.lower()}_challenges", f"{p.lower()}_personality"],
                0.7, "Vedic", (p, "debilitated")))
    return out


def _r_career(idx, birth):
    out = []
    sat_h = idx.planet_house.get(C.SATURN)
    if sat_h == 10:
        out.append(Finding(
            "saturn_10", "career",
            "Saturn in the 10th points to career built on discipline, endurance "
            "and earned authority — slow to start, durable once established.",
            ["saturn_career"], 0.7, "Vedic", (C.SATURN, "house10")))
    tenth = idx.house_lord_house.get(10)
    if tenth and tenth.get("lord_house") in (1, 10, 11, 9):
        out.append(Finding(
            "tenth_lord_strong", "career",
            f"The 10th lord {tenth['lord']} sits in house {tenth['lord_house']}, "
            f"supporting visible professional results.",
            [f"lord_h10_career"], 0.65, "Vedic",
            (tenth["lord"], "career")))
    return out


def _r_relationships(idx, birth):
    out = []
    ven = idx.planet_dignity.get(C.VENUS)
    vh = idx.planet_house.get(C.VENUS)
    if ven == "debilitated":
        out.append(Finding(
            "venus_debil_rel", "relationships",
            "Venus debilitated asks the native to learn self-worth before "
            "partnership flows easily; relationships mature with time.",
            ["venus_challenges", "venus_relationships"], 0.6, "Vedic",
            (C.VENUS, "relationships")))
    seventh = idx.house_lord_house.get(7)
    if seventh and seventh.get("lord_house") in (6, 8, 12):
        out.append(Finding(
            "seventh_lord_dusthana", "relationships",
            f"The 7th lord {seventh['lord']} in house {seventh['lord_house']} "
            f"can bring friction or delay in partnership; conscious effort helps.",
            ["lord_h7_relationships"], 0.6, "Vedic",
            (seventh["lord"], "relationships")))
    if vh in (1, 4, 5, 7):
        out.append(Finding(
            "venus_kendra_rel", "relationships",
            f"Venus in house {vh} favours warmth, attraction and harmony in bonds.",
            ["venus_relationships", "venus_personality"], 0.6, "Vedic",
            (C.VENUS, "relationships")))
    return out


def _r_finance(idx, birth):
    out = []
    if idx.by_id.get("yoga_chandramangala"):
        out.append(Finding(
            "fin_chandramangala", "finance",
            "Chandra-Mangala yoga gives an entrepreneurial, money-motivated streak.",
            ["yoga_chandramangala"], 0.6, "Vedic", ("yoga", "wealth")))
    eleventh = idx.house_lord_house.get(11)
    if eleventh and eleventh.get("lord_house") in (2, 11, 5, 9):
        out.append(Finding(
            "gains_supported", "finance",
            f"The 11th (gains) lord {eleventh['lord']} is well placed — income and "
            f"network growth are supported.",
            ["lord_h11_finance"], 0.6, "Vedic", (eleventh["lord"], "finance")))
    return out


def _r_challenges(idx, birth):
    out = []
    for p in _MALEFICS:
        h = idx.planet_house.get(p)
        if h in (6, 8, 12):
            out.append(Finding(
                f"malefic_dusthana_{p}", "challenges",
                f"{p} in house {h} concentrates effort/friction in that area; "
                f"it can also confer hard-won mastery over those themes.",
                [f"{p.lower()}_challenges"], 0.55, "Vedic", (p, f"house{h}")))
    return out


def _r_dasha_timing(idx, birth):
    if not idx.dasha:
        return []
    md = idx.dasha.get("mahadasha")
    bh = idx.dasha.get("bhukti")
    out = []
    if md:
        benefic = md in _BENEFICS
        cat = "opportunities" if benefic else "risks"
        h = idx.planet_house.get(md)
        out.append(Finding(
            "dasha_md", cat,
            f"The running {md} Mahadasha foregrounds {md}'s significations"
            + (f" and house {h} affairs" if h else "")
            + (" — generally a constructive, opening period."
               if benefic else " — a period rewarding patience and care."),
            ["dasha_now"] + ([f"{md.lower()}_personality"] if md else []),
            0.6, "Dasha", (md, cat)))
    if bh:
        out.append(Finding(
            "dasha_bh", "timing",
            f"Within it, the {bh} Bhukti colours the current months with {bh}'s themes.",
            ["dasha_now"], 0.5, "Dasha", (bh, "timing")))
    return out


def _r_kp_significator(idx, birth):
    """KP-flavoured: the nakshatra (star) lord of a house-occupant is a primary
    significator of that house's results. We surface the 10th-house career one."""
    # find any planet in the 10th
    occ = [p for p, h in idx.planet_house.items() if h == 10]
    if not occ:
        return []
    return [Finding(
        "kp_career_signif", "career",
        f"KP view: {', '.join(occ)} occupy the 10th, so their star-lords act as "
        f"primary significators of career outcomes — examine their dasha periods "
        f"for professional turning points.",
        [f"{occ[0].lower()}_career"], 0.5, "KP", tuple(occ) + ("career",))]


def _r_nadi_budhaditya(idx, birth):
    if idx.planet_house.get(C.SUN) == idx.planet_house.get(C.MERCURY):
        return [Finding(
            "nadi_budhaditya", "career",
            "Sun and Mercury together form Budha-Aditya yoga — sharp intellect, "
            "communication and analytical capability, a career asset.",
            ["sun", "mercury_career"], 0.6, "Nadi", (C.SUN, C.MERCURY, "intellect"))]
    return []


def _r_lalkitab(idx, birth):
    """Lal Kitab-flavoured karmic-debt note (clearly labelled as that tradition)."""
    sat_h = idx.planet_house.get(C.SATURN)
    if sat_h in (1, 5, 8):
        return [Finding(
            "lalkitab_saturn", "challenges",
            f"Lal Kitab reads Saturn in house {sat_h} as an ancestral/karmic "
            f"theme; its remedies (service, discipline, honouring elders) are "
            f"framed as ways to 'settle the account'.",
            ["saturn_challenges", "saturn_personality"], 0.45, "Lal Kitab",
            (C.SATURN, "remedy"))]
    return []


# --- Numerology (name + DOB) ----------------------------------------------- #
_PYTHAGOREAN = {**{c: (i % 9) + 1 for i, c in enumerate("abcdefghijklmnopqrstuvwxyz")}}


def _reduce(n: int) -> int:
    while n > 9 and n not in (11, 22, 33):
        n = sum(int(d) for d in str(n))
    return n


def _r_numerology(idx, birth):
    if birth is None:
        return []
    out = []
    dt = birth.local_datetime
    life = _reduce(sum(int(d) for d in f"{dt.year}{dt.month:02d}{dt.day:02d}"))
    out.append(Finding(
        "num_lifepath", "personality",
        f"Numerology life-path number is {life}, a lens on the native's core "
        f"developmental theme.",
        [], 0.4, "Numerology", ("numerology", f"lifepath{life}")))
    name = unicodedata.normalize("NFKD", birth.name or "").encode("ascii", "ignore").decode().lower()
    letters = [_PYTHAGOREAN[c] for c in name if c in _PYTHAGOREAN]
    if letters:
        expr = _reduce(sum(letters))
        out.append(Finding(
            "num_expression", "career",
            f"Name expression number is {expr}, reflecting outward talents and how "
            f"the native is perceived in work and the world.",
            [], 0.35, "Numerology", ("numerology", f"expression{expr}")))
    return out


RULES = [
    _r_lagna_lord, _r_dignities, _r_career, _r_relationships, _r_finance,
    _r_challenges, _r_dasha_timing, _r_kp_significator, _r_nadi_budhaditya,
    _r_lalkitab, _r_numerology,
]


def run_rules(facts, birth=None, traditions=None) -> list:
    """Fire all rules; optionally filter to a set of traditions."""
    idx = FactIndex(facts)
    valid_ids = set(idx.by_id)
    findings: list[Finding] = []
    for rule in RULES:
        try:
            for fnd in rule(idx, birth):
                # Keep provenance honest: drop any evidence id not actually
                # present in the fact base (rules use convenience ids that may
                # not have fired for this particular chart).
                fnd.evidence = [e for e in fnd.evidence if e in valid_ids]
                findings.append(fnd)
        except Exception:
            # A misfiring rule must never crash the report.
            continue
    if traditions:
        allow = {t.lower() for t in traditions}
        findings = [f for f in findings if f.tradition.lower() in allow]
    return findings

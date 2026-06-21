"""Knowledge retrieval layer.

A small, curated, tradition-tagged knowledge base plus a transparent tag-overlap
retriever. This is deliberately local and dependency-free so the whole system
runs offline; the `retrieve()` interface is the seam where a real vector DB
(e.g. embeddings + FAISS/pgvector) would drop in later without touching callers.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Snippet:
    id: str
    tradition: str
    text: str
    tags: tuple


# Seed KB — interpretive reference material. Each entry is a small, citable unit.
KB: list[Snippet] = [
    Snippet("kb_lagna", "Vedic",
            "The ascendant (lagna) and its lord describe the body, temperament "
            "and the lens through which the native meets life. A strong, "
            "well-placed lagna lord supports vitality and self-direction.",
            ("lagna", "house1", "personality")),
    Snippet("kb_moon", "Vedic",
            "The Moon governs manas — the emotional mind. Its sign and nakshatra "
            "shape instinct, comfort needs and the felt texture of daily life; "
            "Vimshottari dasha is reckoned from it.",
            ("Moon", "personality", "nakshatra")),
    Snippet("kb_saturn", "Vedic",
            "Saturn signifies discipline, time, labour, structure and "
            "renunciation. It delays then consolidates; its lessons are slow but "
            "durable, and it rules Capricorn and Aquarius.",
            ("Saturn", "career", "moksha", "discipline")),
    Snippet("kb_jupiter", "Vedic",
            "Jupiter (Guru) signifies wisdom, ethics, expansion, teachers and "
            "grace. As natural benefic it protects and grows what it touches; it "
            "rules Sagittarius and Pisces.",
            ("Jupiter", "finance", "moksha", "wisdom")),
    Snippet("kb_venus", "Vedic",
            "Venus governs love, beauty, comfort, art and partnership. Its "
            "condition shows how the native gives and receives affection and "
            "values.",
            ("Venus", "relationships", "art")),
    Snippet("kb_10th", "Vedic",
            "The 10th house (karma-bhava) is career, status and action in the "
            "world. Planets here and the 10th lord's placement shape vocation "
            "and public standing.",
            ("house10", "career")),
    Snippet("kb_dusthana", "Vedic",
            "Houses 6, 8 and 12 (dusthanas) carry friction, debt, upheaval and "
            "loss — but also service, transformation and liberation. Malefics "
            "here can grant hard-won mastery.",
            ("house6", "house8", "house12", "challenges", "moksha")),
    Snippet("kb_dasha", "Dasha",
            "The Vimshottari dasha system divides life into planetary periods. "
            "The active Mahadasha and Bhukti lords colour the themes and timing "
            "of events; benefic-period windows favour initiatives.",
            ("dasha", "timing", "opportunities", "risks")),
    Snippet("kb_kp", "KP",
            "Krishnamurti Paddhati emphasises sub-lords and stellar (nakshatra) "
            "significators. A planet gives results primarily of the house owned "
            "by its star-lord, refining event timing and outcome direction.",
            ("KP", "career", "timing", "significator")),
    Snippet("kb_nadi", "Nadi",
            "Nadi astrology reads planetary conjunctions and progressions as "
            "fated patterns. Combinations like Budha-Aditya (Sun+Mercury) mark "
            "distinctive talents.",
            ("Nadi", "intellect", "career")),
    Snippet("kb_lalkitab", "Lal Kitab",
            "Lal Kitab frames placements as karmic debts with practical, "
            "low-cost remedies (acts of service, charity, conduct) rather than "
            "ritual — a folk-remedial tradition distinct from classical Jyotish.",
            ("Lal Kitab", "remedy", "challenges")),
    Snippet("kb_numerology", "Numerology",
            "Numerology derives a life-path number from the birth date and an "
            "expression number from the name, read as complementary lenses on "
            "core purpose and outward talent.",
            ("numerology", "personality", "career")),
    Snippet("kb_moksha_shift", "Correction",
            "This app's correction thesis: as the equinox precesses out of Aries, "
            "the liberation (12th-house) significator moves from Jupiter toward "
            "Saturn — reframing the spiritual path from expansive grace toward "
            "disciplined renunciation.",
            ("moksha", "correction", "Saturn", "Jupiter")),
    Snippet("kb_exalt", "Vedic",
            "An exalted planet expresses its significations at peak strength; a "
            "debilitated one must work to mature them. Neecha-bhanga can cancel "
            "debilitation when specific conditions are met.",
            ("exalted", "debilitated", "personality", "challenges")),
]


def retrieve(tags, k: int = 4, traditions=None) -> list:
    """Return up to ``k`` snippets ranked by tag overlap with ``tags``."""
    want = {str(t).lower() for t in tags if t}
    allow = {t.lower() for t in traditions} if traditions else None
    scored = []
    for s in KB:
        if allow and s.tradition.lower() not in allow:
            continue
        overlap = len(want & {t.lower() for t in s.tags})
        if overlap:
            scored.append((overlap, s))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [s for _, s in scored[:k]]

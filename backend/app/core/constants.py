"""Static Jyotish domain constants.

These are deliberately framework-agnostic plain Python so they can be unit
tested and reused by the correction engine, divisional charts and the dasha
calculator without importing the ephemeris layer.
"""
from __future__ import annotations

# --- Planets -----------------------------------------------------------------
# We use short stable string ids internally and map to Swiss Ephemeris numeric
# ids in ephemeris.py. Rahu/Ketu are the lunar nodes (Ketu = Rahu + 180).
SUN = "Sun"
MOON = "Moon"
MARS = "Mars"
MERCURY = "Mercury"
JUPITER = "Jupiter"
VENUS = "Venus"
SATURN = "Saturn"
RAHU = "Rahu"
KETU = "Ketu"

# The seven classical grahas that own signs (nodes do not own signs in the
# traditional 7-lord scheme used for Kalapurusha house lordship).
SIGN_OWNERS = (SUN, MOON, MARS, MERCURY, JUPITER, VENUS, SATURN)

PLANETS = (SUN, MOON, MARS, MERCURY, JUPITER, VENUS, SATURN, RAHU, KETU)

# --- Signs (Rasi) ------------------------------------------------------------
SIGNS = (
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
)

# Traditional 7-planet sign lords, indexed by sign 0..11.
SIGN_LORDS = (
    MARS,     # Aries
    VENUS,    # Taurus
    MERCURY,  # Gemini
    MOON,     # Cancer
    SUN,      # Leo
    MERCURY,  # Virgo
    VENUS,    # Libra
    MARS,     # Scorpio
    JUPITER,  # Sagittarius
    SATURN,   # Capricorn
    SATURN,   # Aquarius
    JUPITER,  # Pisces
)

# Element / modality kept for UI flavour and Ages module.
SIGN_ELEMENT = (
    "Fire", "Earth", "Air", "Water", "Fire", "Earth",
    "Air", "Water", "Fire", "Earth", "Air", "Water",
)

# --- House significations (Bhava) -------------------------------------------
# The four Purusharthas (aims of life) map to house quadruplicities.
# Moksha (liberation) houses are 4, 8, 12; the 12th is the primary
# "liberation / dissolution" house and is what the Correction Engine watches
# for the marquee Jupiter -> Saturn moksha-karaka shift.
PURUSHARTHA = {
    "dharma": (1, 5, 9),   # duty / meaning
    "artha": (2, 6, 10),   # wealth / resources
    "kama": (3, 7, 11),    # desire / relationships
    "moksha": (4, 8, 12),  # liberation
}
PRIMARY_MOKSHA_HOUSE = 12  # Vyaya / liberation / transcendence

HOUSE_THEMES = {
    1: "Self, body, vitality, the ascending impulse (Lagna)",
    2: "Wealth, speech, family, sustenance",
    3: "Courage, siblings, effort, communication",
    4: "Home, mother, inner peace, foundations",
    5: "Intelligence, children, creativity, past merit",
    6: "Health, debts, enemies, service",
    7: "Partnership, marriage, the other",
    8: "Transformation, longevity, the occult, sudden change",
    9: "Dharma, fortune, the guru, higher wisdom",
    10: "Career, status, action in the world",
    11: "Gains, networks, fulfilment of desire",
    12: "Liberation (moksha), loss, the otherworld, dissolution",
}

# --- Nakshatras --------------------------------------------------------------
NAKSHATRAS = (
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
    "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha",
    "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana",
    "Dhanishta", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada",
    "Revati",
)
NAKSHATRA_SPAN = 360.0 / 27.0  # 13°20'

# Vimshottari dasha sequence and lengths (years). Total = 120.
VIMSHOTTARI_SEQUENCE = (
    (KETU, 7), (VENUS, 20), (SUN, 6), (MOON, 10), (MARS, 7),
    (RAHU, 18), (JUPITER, 16), (SATURN, 19), (MERCURY, 17),
)
VIMSHOTTARI_TOTAL_YEARS = 120

# Nakshatra -> starting dasha lord follows the same 9-fold cycle.
def nakshatra_dasha_lord(nak_index: int) -> str:
    return VIMSHOTTARI_SEQUENCE[nak_index % 9][0]


# --- Natural karakas (significators) ----------------------------------------
# Traditional natural significators. The Correction Engine recomputes the
# *moksha* karaka structurally rather than reading it from this table, but we
# keep the conventional values for the "Traditional" column.
NATURAL_KARAKAS = {
    "atma (soul)": SUN,
    "manas (mind)": MOON,
    "valour": MARS,
    "intellect/speech": MERCURY,
    "wisdom/dharma (jiva)": JUPITER,
    "love/comfort": VENUS,
    "sorrow/discipline/longevity": SATURN,
}
TRADITIONAL_MOKSHA_KARAKA = JUPITER  # lord of natural 9th & 12th (Sag/Pisces)


# --- Helpers -----------------------------------------------------------------
def sign_of(longitude: float) -> int:
    """Sign index 0..11 for an ecliptic longitude in degrees."""
    return int(longitude % 360.0 // 30.0)


def sign_name(longitude_or_index) -> str:
    idx = longitude_or_index
    if isinstance(longitude_or_index, float) or longitude_or_index >= 12:
        idx = sign_of(float(longitude_or_index))
    return SIGNS[int(idx) % 12]


def lord_of_sign(sign_index: int) -> str:
    return SIGN_LORDS[sign_index % 12]


def nakshatra_of(longitude: float):
    """Return (index, name, pada 1..4) for a sidereal longitude."""
    lon = longitude % 360.0
    idx = int(lon // NAKSHATRA_SPAN)
    within = lon - idx * NAKSHATRA_SPAN
    pada = int(within // (NAKSHATRA_SPAN / 4)) + 1
    return idx, NAKSHATRAS[idx], pada

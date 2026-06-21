"""The Correction Engine — the centerpiece of the app.

Conventional Jyotish pins the Kalapurusha (cosmic-man) chart to Aries = 1st
house permanently. This engine instead re-anchors the 1st house to the sidereal
sign the tropical vernal equinox *currently* occupies, then recomputes every
house lord and the derived significators, and diffs the two frames.

THESIS, NOT CONSENSUS: this re-anchoring is a documented reinterpretation
derived from a precession-based argument. It is deliberately distinct from
mainstream Jyotish and is not a scientific claim. See DISCLAIMER.md.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import constants as C
from .ayanamsa import current_age, drift_since_last_correction, CurrentAge

TRADITIONAL_FIRST_SIGN = 0  # Aries


@dataclass
class HouseLordRow:
    house: int
    theme: str
    traditional_sign: str
    traditional_lord: str
    corrected_sign: str
    corrected_lord: str
    changed: bool


@dataclass
class SignificatorShift:
    label: str
    houses: tuple
    traditional_lords: tuple
    corrected_lords: tuple
    changed: bool
    explanation: str


@dataclass
class CorrectionResult:
    age: CurrentAge
    drift: dict
    traditional_first_sign: str
    corrected_first_sign: str
    house_lords: list = field(default_factory=list)
    moksha: dict = field(default_factory=dict)
    lagna: dict = field(default_factory=dict)
    significator_shifts: list = field(default_factory=list)
    native_overlay: list = field(default_factory=list)
    summary: str = ""


def _house_to_sign(first_sign: int, house: int) -> int:
    return (first_sign + house - 1) % 12


def _lord(first_sign: int, house: int) -> str:
    return C.lord_of_sign(_house_to_sign(first_sign, house))


def _lords_for_houses(first_sign: int, houses: tuple) -> tuple:
    return tuple(_lord(first_sign, h) for h in houses)


def compute_correction(
    jd_ut: float, current_year: float, ayanamsa_name: str = "lahiri",
    chart=None,
) -> CorrectionResult:
    """Build the Traditional vs Corrected Kalapurusha diff.

    ``chart`` (optional) is a native D1 chart; if given, we overlay how each of
    the native's planets changes Kalapurusha house under the corrected anchor.
    """
    age = current_age(jd_ut, ayanamsa_name)
    corrected_first = age.sign_index
    drift = drift_since_last_correction(current_year)

    # --- house lord table -----------------------------------------------------
    rows: list[HouseLordRow] = []
    for h in range(1, 13):
        t_sign = _house_to_sign(TRADITIONAL_FIRST_SIGN, h)
        c_sign = _house_to_sign(corrected_first, h)
        t_lord = C.lord_of_sign(t_sign)
        c_lord = C.lord_of_sign(c_sign)
        rows.append(HouseLordRow(
            house=h,
            theme=C.HOUSE_THEMES[h],
            traditional_sign=C.SIGNS[t_sign],
            traditional_lord=t_lord,
            corrected_sign=C.SIGNS[c_sign],
            corrected_lord=c_lord,
            changed=(t_lord != c_lord),
        ))

    # --- marquee: moksha karaka (lord of the 12th / liberation house) --------
    mh = C.PRIMARY_MOKSHA_HOUSE
    t_moksha_sign = _house_to_sign(TRADITIONAL_FIRST_SIGN, mh)
    c_moksha_sign = _house_to_sign(corrected_first, mh)
    t_moksha = C.lord_of_sign(t_moksha_sign)
    c_moksha = C.lord_of_sign(c_moksha_sign)
    moksha = {
        "house": mh,
        "traditional_sign": C.SIGNS[t_moksha_sign],
        "traditional_karaka": t_moksha,
        "corrected_sign": C.SIGNS[c_moksha_sign],
        "corrected_karaka": c_moksha,
        "changed": t_moksha != c_moksha,
        "explanation": (
            f"Traditionally the 12th (moksha/liberation) house carries "
            f"{C.SIGNS[t_moksha_sign]}, ruled by {t_moksha}, making {t_moksha} "
            f"the natural significator of liberation. With the 1st house "
            f"re-anchored to {C.SIGNS[corrected_first]} (the sign the vernal "
            f"equinox now occupies), the 12th house carries "
            f"{C.SIGNS[c_moksha_sign]}, ruled by {c_moksha}. The path to moksha "
            f"thus shifts from {t_moksha}'s expansive grace toward {c_moksha}'s "
            f"discipline and renunciation."
        ),
    }

    # --- lagna lord -----------------------------------------------------------
    t_lagna_lord = C.lord_of_sign(TRADITIONAL_FIRST_SIGN)
    c_lagna_lord = C.lord_of_sign(corrected_first)
    lagna = {
        "traditional_sign": C.SIGNS[TRADITIONAL_FIRST_SIGN],
        "traditional_lord": t_lagna_lord,
        "corrected_sign": C.SIGNS[corrected_first],
        "corrected_lord": c_lagna_lord,
        "changed": t_lagna_lord != c_lagna_lord,
    }

    # --- purushartha significator shifts -------------------------------------
    shifts: list[SignificatorShift] = []
    explain = {
        "dharma": "duty, meaning and fortune",
        "artha": "wealth, work and resources",
        "kama": "desire, partnership and gains",
        "moksha": "liberation, surrender and dissolution",
    }
    for key, houses in C.PURUSHARTHA.items():
        t = _lords_for_houses(TRADITIONAL_FIRST_SIGN, houses)
        c = _lords_for_houses(corrected_first, houses)
        shifts.append(SignificatorShift(
            label=key,
            houses=houses,
            traditional_lords=t,
            corrected_lords=c,
            changed=(t != c),
            explanation=(
                f"The {key} axis ({explain[key]}) is governed by {', '.join(dict.fromkeys(t))} "
                f"traditionally and by {', '.join(dict.fromkeys(c))} under correction."
            ),
        ))

    # --- native overlay (optional) -------------------------------------------
    overlay: list = []
    if chart is not None:
        for name in C.PLANETS:
            body = chart.bodies.get(name)
            if body is None:
                continue
            s = body.sign_index
            t_house = (s - TRADITIONAL_FIRST_SIGN) % 12 + 1
            c_house = (s - corrected_first) % 12 + 1
            overlay.append({
                "planet": name,
                "sign": C.SIGNS[s],
                "traditional_kalapurusha_house": t_house,
                "traditional_theme": C.HOUSE_THEMES[t_house],
                "corrected_kalapurusha_house": c_house,
                "corrected_theme": C.HOUSE_THEMES[c_house],
                "changed": t_house != c_house,
            })

    changed_houses = [r.house for r in rows if r.changed]
    summary = (
        f"The vernal equinox now sits in sidereal {age.sign_name} "
        f"({age.percent_through_sign:.1f}% toward {age.next_sign_name}), about "
        f"{drift['drift_degrees']:.1f}° of drift since the ~{drift['reference_epoch_ce']} CE "
        f"correction. Re-anchoring the Kalapurusha 1st house from Aries to "
        f"{age.sign_name} changes the lordship of {len(changed_houses)} of 12 houses. "
        f"Most consequentially, the moksha-karaka shifts "
        f"{moksha['traditional_karaka']} → {moksha['corrected_karaka']}."
    )

    return CorrectionResult(
        age=age,
        drift=drift,
        traditional_first_sign=C.SIGNS[TRADITIONAL_FIRST_SIGN],
        corrected_first_sign=C.SIGNS[corrected_first],
        house_lords=rows,
        moksha=moksha,
        lagna=lagna,
        significator_shifts=shifts,
        native_overlay=overlay,
        summary=summary,
    )

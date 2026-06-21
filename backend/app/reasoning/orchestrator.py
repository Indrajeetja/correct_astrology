"""Report orchestration: facts → rules → retrieval → LLM synthesis → sections.

This is the LangGraph-style pipeline, written as an explicit, inspectable
sequence (no hidden graph framework needed for a fixed pipeline). Each output
section is grounded in deterministic Findings plus retrieved knowledge; the LLM
narrates, and when the LLM is unavailable we fall back to assembling the same
findings into readable text — so the report is always producible.
"""
from __future__ import annotations

from . import knowledge, llm
from .facts import extract_facts
from .rules import run_rules

DISCLAIMER = (
    "For cultural, educational and entertainment exploration only — not "
    "scientific fact or professional advice. The corrected model is a "
    "precession-based reinterpretation, distinct from mainstream Jyotish."
)

SYSTEM = (
    "You are an interpretation writer for a Vedic-astrology exploration app. "
    "You will be given a set of FINDINGS (each already derived from the birth "
    "chart by a rule engine) and reference KNOWLEDGE snippets. Write a clear, "
    "warm, second-person section that synthesises ONLY those findings and "
    "knowledge — do not introduce chart claims that are not in the findings. "
    "Be specific, avoid fatalism, frame difficulties as growth. 2-4 short "
    "paragraphs. Do not add a disclaimer (the app adds one). Do not invent "
    "dates, planets, or placements."
)

# section key -> (title, [finding categories])
SECTIONS = {
    "personality": ("Personality Analysis", ["personality"]),
    "relationships": ("Relationship Insights", ["relationships"]),
    "career": ("Career Insights", ["career"]),
    "finance": ("Financial Themes", ["finance"]),
    "challenges": ("Life Challenges", ["challenges"]),
    "opportunities": ("Opportunity Periods", ["opportunities", "timing"]),
    "risks": ("Risk Periods", ["risks"]),
    "forecast": ("Month-by-Month Forecast", ["timing"]),
    "actions": ("Action Recommendations", []),  # synthesises across all
}

DEFAULT_SECTIONS = list(SECTIONS.keys())


def _grounding_text(findings, snippets, extra=""):
    lines = ["FINDINGS:"]
    for f in findings:
        lines.append(f"- ({f.tradition}, conf {f.confidence:.2f}) {f.statement}")
    if not findings:
        lines.append("- (no specific findings in this category)")
    lines.append("\nKNOWLEDGE:")
    for s in snippets:
        lines.append(f"- ({s.tradition}) {s.text}")
    if extra:
        lines.append("\nADDITIONAL CONTEXT:\n" + extra)
    return "\n".join(lines)


def _fallback_text(title, findings, extra=""):
    if not findings and not extra:
        return f"No specific {title.lower()} indicators surfaced for this chart."
    parts = [f.statement for f in findings]
    if extra:
        parts.append(extra)
    return " ".join(parts)


def _next_12_months(periods, now_jd):
    """Bhuktis overlapping the next ~365 days, for the monthly forecast."""
    horizon = now_jd + 365.25
    out = []
    for md in periods:
        for bh in md.sub_periods:
            if bh.end_jd >= now_jd and bh.start_jd <= horizon:
                out.append({
                    "mahadasha": md.lord, "bhukti": bh.lord,
                    "start": bh.start_date, "end": bh.end_date,
                })
    return out[:8]


def build_report(chart, correction, periods, current_md_bh, birth, now_jd,
                 sections=None, traditions=None, use_llm=True):
    facts = extract_facts(chart, correction, current_md_bh)
    findings = run_rules(facts, birth=birth, traditions=traditions)
    by_cat = {}
    for f in findings:
        by_cat.setdefault(f.category, []).append(f)

    requested = sections or DEFAULT_SECTIONS
    forecast_rows = _next_12_months(periods, now_jd)
    out_sections = []

    for key in requested:
        if key not in SECTIONS:
            continue
        title, cats = SECTIONS[key]

        if key == "actions":
            sec_findings = findings  # synthesise across everything
        else:
            sec_findings = [f for c in cats for f in by_cat.get(c, [])]

        tags = tuple(t for f in sec_findings for t in f.tags)
        snippets = knowledge.retrieve(tags or (key,), k=3, traditions=traditions)

        # data_extra is shown in both LLM and offline modes; prompt_hint steers
        # the LLM only (never leaks into the deterministic fallback text).
        data_extra, prompt_hint = "", ""
        if key == "forecast" and forecast_rows:
            data_extra = "Upcoming Vimshottari sub-periods:\n" + "\n".join(
                f"  {r['mahadasha']}/{r['bhukti']}: {r['start']} → {r['end']}"
                for r in forecast_rows)
        if key == "actions":
            prompt_hint = ("Write 4-6 concrete, practical recommendations "
                           "(habits, timing, focus areas) grounded in the "
                           "findings above.")

        text = None
        if use_llm:
            user = _grounding_text(sec_findings, snippets,
                                   "\n".join(p for p in (data_extra, prompt_hint) if p))
            text = llm.generate(SYSTEM, user)
        if not text:
            text = _fallback_text(title, sec_findings, data_extra)

        out_sections.append({
            "key": key,
            "title": title,
            "text": text,
            "evidence": sorted({fid for f in sec_findings for fid in f.evidence}),
            "findings": [
                {"statement": f.statement, "tradition": f.tradition,
                 "confidence": f.confidence} for f in sec_findings
            ],
            "knowledge": [s.id for s in snippets],
        })

    return {
        "name": birth.name,
        "llm_used": use_llm and llm.available(),
        "model": llm.MODEL if (use_llm and llm.available()) else None,
        "sections": out_sections,
        "forecast_rows": forecast_rows,
        "facts": [
            {"id": f.id, "category": f.category, "statement": f.statement}
            for f in facts
        ],
        "all_findings": [
            {"id": f.id, "category": f.category, "statement": f.statement,
             "tradition": f.tradition, "confidence": f.confidence,
             "evidence": f.evidence} for f in findings
        ],
        "disclaimer": DISCLAIMER,
    }

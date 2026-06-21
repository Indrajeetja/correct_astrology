"""Reasoning-layer tests — all deterministic, no network calls."""
from datetime import datetime

import swisseph as swe

from app.core.chart import BirthData, build_chart
from app.core.correction import compute_correction
from app.core import dasha as D
from app.core import constants as C
from app.reasoning.facts import extract_facts
from app.reasoning.rules import run_rules, FactIndex
from app.reasoning import knowledge
from app.reasoning.orchestrator import build_report, DEFAULT_SECTIONS
from app.reasoning.report import to_markdown


def _setup():
    birth = BirthData("Seed Native", datetime(1990, 8, 15, 7, 45, 30),
                      "Asia/Kolkata", 19.0760, 72.8777, "Mumbai")
    chart = build_chart(birth, "sidereal", "lahiri")
    corr = compute_correction(chart.julian_day_ut, 1990, "lahiri", chart)
    periods = D.compute_vimshottari(chart.bodies[C.MOON].longitude,
                                    chart.julian_day_ut)
    now_jd = swe.julday(2026, 6, 20, 12, swe.GREG_CAL)
    md, bh = D.current_period(periods, now_jd)
    return birth, chart, corr, periods, (md.lord if md else None,
                                         bh.lord if bh else None), now_jd


def test_facts_are_grounded_and_tagged():
    birth, chart, corr, _, cur, _ = _setup()
    facts = extract_facts(chart, corr, cur)
    assert any(f.id == "lagna" for f in facts)
    assert any(f.id == "moon" for f in facts)
    assert any(f.category == "meta" and "moksha" in f.statement.lower()
               for f in facts)
    # every fact carries at least one retrieval tag
    assert all(len(f.tags) >= 1 for f in facts)


def test_rules_findings_have_provenance():
    birth, chart, corr, _, cur, _ = _setup()
    facts = extract_facts(chart, corr, cur)
    findings = run_rules(facts, birth=birth)
    assert findings, "expected at least some findings"
    fact_ids = {f.id for f in facts}
    for fnd in findings:
        # evidence must reference real facts (numerology rules may have none)
        for ev in fnd.evidence:
            assert ev in fact_ids, ev
        assert 0 < fnd.confidence <= 1


def test_numerology_lifepath_is_deterministic():
    birth, _, _, _, _, _ = _setup()
    findings = run_rules([], birth=birth, traditions=["Numerology"])
    lp = [f for f in findings if f.id == "num_lifepath"]
    assert lp and "life-path number is" in lp[0].statement


def test_tradition_filter():
    birth, chart, corr, _, cur, _ = _setup()
    facts = extract_facts(chart, corr, cur)
    only_vedic = run_rules(facts, birth=birth, traditions=["Vedic"])
    assert only_vedic
    assert all(f.tradition == "Vedic" for f in only_vedic)


def test_knowledge_retrieval_ranks_by_tag_overlap():
    snips = knowledge.retrieve(("Saturn", "moksha", "career"), k=3)
    assert snips
    assert any("Saturn" in s.text for s in snips)


def test_report_builds_all_sections_offline():
    birth, chart, corr, periods, cur, now_jd = _setup()
    report = build_report(chart, corr, periods, cur, birth, now_jd,
                          use_llm=False)
    assert report["llm_used"] is False
    keys = {s["key"] for s in report["sections"]}
    assert keys == set(DEFAULT_SECTIONS)
    # every section has non-empty text
    for s in report["sections"]:
        assert s["text"].strip()
    # explainability appendix present
    assert report["all_findings"]


def test_markdown_render_contains_evidence_section():
    birth, chart, corr, periods, cur, now_jd = _setup()
    report = build_report(chart, corr, periods, cur, birth, now_jd, use_llm=False)
    md = to_markdown(report)
    assert "# Astrological Report" in md
    assert "## Why (evidence)" in md
    assert "Personality Analysis" in md

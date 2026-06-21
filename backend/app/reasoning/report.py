"""Render a built report dict to Markdown (with an explainability appendix)."""
from __future__ import annotations


def to_markdown(report: dict) -> str:
    lines = [f"# Astrological Report — {report['name']}", ""]
    engine = (f"_Synthesis: Claude ({report['model']})_"
              if report.get("llm_used") else "_Synthesis: rule-based (offline)_")
    lines += [engine, "", f"> {report['disclaimer']}", ""]

    for sec in report["sections"]:
        lines.append(f"## {sec['title']}")
        lines.append("")
        lines.append(sec["text"])
        lines.append("")

    rows = report.get("forecast_rows") or []
    if rows:
        lines += ["## Timeline (upcoming sub-periods)", "",
                  "| Period | From | To |", "| --- | --- | --- |"]
        for r in rows:
            lines.append(f"| {r['mahadasha']}/{r['bhukti']} | {r['start']} | {r['end']} |")
        lines.append("")

    # Explainability appendix — every finding with its tradition.
    lines += ["## Why (evidence)", "",
              "Each section is grounded in these rule-derived findings:", ""]
    for f in report["all_findings"]:
        lines.append(f"- **{f['tradition']}** · {f['statement']} "
                     f"_(confidence {f['confidence']:.2f})_")
    lines.append("")
    return "\n".join(lines)

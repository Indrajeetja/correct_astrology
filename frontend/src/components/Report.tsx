import { useEffect, useState } from "react";
import {
  getReport, getInterpretStatus, type BirthForm, type Report as ReportT,
} from "../api";

export function ReportPanel({ form }: { form: BirthForm }) {
  const [report, setReport] = useState<ReportT | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [llm, setLlm] = useState<{ available: boolean; model: string } | null>(null);
  const [openEvidence, setOpenEvidence] = useState<Record<string, boolean>>({});

  useEffect(() => {
    getInterpretStatus()
      .then((s) => setLlm({ available: s.llm_available, model: s.model }))
      .catch(() => setLlm({ available: false, model: "claude-opus-4-8" }));
  }, []);

  async function run() {
    setLoading(true);
    setError(null);
    try {
      const r = await getReport(form);
      setReport(r.report);
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="card">
      <h2>
        Interpretation Report{" "}
        {llm && (
          <span className={`pill ${llm.available ? "pill-on" : "pill-off"}`}>
            {llm.available ? `Claude (${llm.model})` : "rule-based · offline"}
          </span>
        )}
      </h2>
      <p className="sub">
        Rule-based reasoning engine + knowledge retrieval, narrated by Claude when
        a key is configured (otherwise deterministic fallback). Every section is
        grounded in explainable findings.
      </p>
      <button onClick={run} disabled={loading}>
        {loading ? "Generating…" : "Generate report"}
      </button>
      {error && <p className="error">{error}</p>}

      {report && (
        <div className="report">
          {report.sections.map((s) => (
            <div key={s.key} className="report-section">
              <h3>{s.title}</h3>
              {s.text.split("\n").filter(Boolean).map((p, i) => (
                <p key={i}>{p}</p>
              ))}
              {s.findings.length > 0 && (
                <>
                  <button className="link"
                          onClick={() => setOpenEvidence((o) => ({ ...o, [s.key]: !o[s.key] }))}>
                    {openEvidence[s.key] ? "Hide" : "Why?"} ({s.findings.length} findings)
                  </button>
                  {openEvidence[s.key] && (
                    <ul className="evidence-list">
                      {s.findings.map((f, i) => (
                        <li key={i}>
                          <span className="trad">{f.tradition}</span> {f.statement}{" "}
                          <span className="conf">conf {f.confidence.toFixed(2)}</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </>
              )}
            </div>
          ))}
          {report.forecast_rows.length > 0 && (
            <div className="report-section">
              <h3>Upcoming periods</h3>
              <table className="diff">
                <thead><tr><th>Period</th><th>From</th><th>To</th></tr></thead>
                <tbody>
                  {report.forecast_rows.map((r, i) => (
                    <tr key={i}>
                      <td>{r.mahadasha}/{r.bhukti}</td>
                      <td>{r.start}</td><td>{r.end}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </section>
  );
}

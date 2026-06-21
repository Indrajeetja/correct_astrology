import { useState } from "react";
import {
  getEarthLuck, getAscendantLuck, getCalendarCorrection,
  type BirthForm, type EarthLuck, type AscendantLuck, type CalendarCorrection,
} from "../api";

const DIRS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW", "Center"];
const FUNCS = ["", "kitchen", "toilet", "pooja", "bedroom", "entrance",
  "water", "living", "study", "store"];
const DIR_COLOR: Record<string, string> = {
  N: "#3b82f6", NE: "#22d3ee", E: "#10b981", SE: "#f59e0b", S: "#ef4444",
  SW: "#a855f7", W: "#6366f1", NW: "#14b8a6", Center: "#6b7280",
};

export function ThreeLucks({ form }: { form: BirthForm }) {
  return (
    <section className="card">
      <h2>The Three Lucks <span className="pill pill-off">Phase 3</span></h2>
      <p className="sub">
        Heaven Luck is the chart above. Here are the other two — Earth Luck
        (Vastu/Nadi) and Ascendant Luck (lineage) — plus the calendar-correction
        tool.
      </p>
      <EarthLuckPanel form={form} />
      <AscendantLuckPanel form={form} />
      <CalendarPanel ayanamsa={form.ayanamsa} />
    </section>
  );
}

function EarthLuckPanel({ form }: { form: BirthForm }) {
  const [plan, setPlan] = useState<Record<string, string>>({
    SE: "kitchen", NE: "pooja", SW: "bedroom", NW: "toilet",
  });
  const [data, setData] = useState<EarthLuck | null>(null);
  const [loading, setLoading] = useState(false);

  async function run() {
    setLoading(true);
    try {
      const clean = Object.fromEntries(Object.entries(plan).filter(([, v]) => v));
      setData(await getEarthLuck({ ...form, floor_plan: clean }));
    } finally { setLoading(false); }
  }

  return (
    <div className="luck-block">
      <h3>🜃 Earth Luck — Vastu Purusha Mandala + Nadi</h3>
      <div className="plan-grid">
        {DIRS.map((d) => (
          <label key={d} className="plan-cell">
            <span style={{ color: DIR_COLOR[d] }}>{d}</span>
            <select value={plan[d] || ""}
                    onChange={(e) => setPlan((p) => ({ ...p, [d]: e.target.value }))}>
              {FUNCS.map((f) => <option key={f} value={f}>{f || "—"}</option>)}
            </select>
          </label>
        ))}
      </div>
      <button onClick={run} disabled={loading}>
        {loading ? "Computing…" : "Compute Earth Luck"}
      </button>
      {data && (
        <div className="earth-result">
          <Mandala data={data} />
          <div className="earth-info">
            <p>
              Birth nadi cell <b>#{data.birth_nadi_cell.nadi_index + 1}/64</b> ·
              direction <b style={{ color: DIR_COLOR[data.birth_nadi_cell.direction] }}>
                {data.birth_nadi_cell.direction}</b> · hexagram{" "}
              {data.birth_nadi_cell.hexagram_number} {data.birth_nadi_cell.hexagram}.
            </p>
            <ul className="evidence-list">
              {data.floor_plan.placements.map((p, i) => (
                <li key={i} className={`status-${p.status}`}>{p.note}</li>
              ))}
            </ul>
            {data.floor_plan.flags.map((f, i) => (
              <p key={i} className="error">⚠ {f}</p>
            ))}
            <details>
              <summary>Flying-Stars / Xuan Kong Da Gua reference</summary>
              <p className="sub">{data.skdg_reference}</p>
            </details>
          </div>
        </div>
      )}
    </div>
  );
}

function Mandala({ data }: { data: EarthLuck }) {
  const S = 28, N = 8;
  const birth = data.birth_nadi_cell.nadi_index;
  return (
    <svg viewBox={`0 0 ${S * N} ${S * N}`} className="mandala">
      {data.mandala.map((c) => {
        const isBirth = c.index === birth;
        return (
          <g key={c.index}>
            <rect x={c.col * S} y={c.row * S} width={S} height={S}
                  fill={DIR_COLOR[c.direction]} fillOpacity={isBirth ? 0.85 : 0.18}
                  stroke={isBirth ? "#fff" : "#2a2f3d"}
                  strokeWidth={isBirth ? 2 : 0.5} />
            <text x={c.col * S + S / 2} y={c.row * S + S / 2 + 3}
                  textAnchor="middle" fontSize="9"
                  fill={isBirth ? "#0e1016" : "#9aa3b2"}>{c.hexagram_number}</text>
          </g>
        );
      })}
    </svg>
  );
}

function emptyParent(name: string): BirthForm {
  return { name, local_datetime: "1960-01-01T12:00:00",
    place: "Mumbai, India", ayanamsa: "lahiri" };
}

function AscendantLuckPanel({ form }: { form: BirthForm }) {
  const [parents, setParents] = useState<BirthForm[]>([emptyParent("Parent A")]);
  const [data, setData] = useState<AscendantLuck | null>(null);
  const [loading, setLoading] = useState(false);

  const upd = (i: number, k: keyof BirthForm, v: string | number) =>
    setParents((ps) => ps.map((p, j) => j === i ? { ...p, [k]: v } : p));

  async function run() {
    setLoading(true);
    try { setData(await getAscendantLuck(form, parents)); }
    finally { setLoading(false); }
  }

  return (
    <div className="luck-block">
      <h3>🜂 Ascendant Luck — lineage (parents' 5th house)</h3>
      {parents.map((p, i) => (
        <div key={i} className="parent-row">
          <input value={p.name} onChange={(e) => upd(i, "name", e.target.value)} />
          <input type="datetime-local" step={1} value={p.local_datetime}
                 onChange={(e) => upd(i, "local_datetime", e.target.value)} />
          <input value={p.place} placeholder="Place of birth"
                 onChange={(e) => upd(i, "place", e.target.value)} />
        </div>
      ))}
      <div className="row-actions">
        {parents.length < 2 && (
          <button className="link" onClick={() =>
            setParents((p) => [...p, emptyParent("Parent B")])}>+ add parent</button>
        )}
        <button onClick={run} disabled={loading}>
          {loading ? "Comparing…" : "Compare lineage"}
        </button>
      </div>
      {data && (
        <div className="earth-info">
          <p>Child: ascendant <b>{data.child.ascendant}</b>, 5th house{" "}
            <b>{data.child.fifth_house_sign}</b> (lord {data.child.fifth_lord}).</p>
          {data.parents.map((p, i) => (
            <div key={i}>
              <p><b>{p.summary.name}</b> — 5th house {p.summary.fifth_house_sign}
                {" "}(lord {p.summary.fifth_lord}).</p>
              <ul className="evidence-list">
                {p.resonances.length
                  ? p.resonances.map((r, j) => <li key={j}>{r}</li>)
                  : <li>No direct 5th-house resonance.</li>}
              </ul>
            </div>
          ))}
          <p className="summary">{data.verdict}</p>
        </div>
      )}
    </div>
  );
}

function CalendarPanel({ ayanamsa }: { ayanamsa: string }) {
  const [year, setYear] = useState(2026);
  const [data, setData] = useState<CalendarCorrection | null>(null);
  const [loading, setLoading] = useState(false);

  async function run() {
    setLoading(true);
    try { setData(await getCalendarCorrection(year, ayanamsa === "corrected" ? "lahiri" : ayanamsa)); }
    finally { setLoading(false); }
  }

  return (
    <div className="luck-block">
      <h3>🜔 Calendar Correction — True Samvatsara</h3>
      <div className="row-actions">
        <label>Year
          <input type="number" value={year} style={{ width: 100 }}
                 onChange={(e) => setYear(+e.target.value)} /></label>
        <button onClick={run} disabled={loading}>
          {loading ? "Computing…" : "Compute drift"}
        </button>
      </div>
      {data && (
        <div className="earth-info">
          <p>{data.explanation}</p>
          <table className="diff">
            <thead><tr><th>Year</th><th>Ayanamsa</th><th>Mesha Sankranti</th><th>Drift</th></tr></thead>
            <tbody>
              {data.projected_drift.map((r) => (
                <tr key={r.year} className={r.projected ? "" : "row-changed"}>
                  <td>{r.year}{r.projected ? "" : " (now)"}</td>
                  <td>{r.ayanamsa_degrees}°</td>
                  <td>{r.mesha_sankranti}</td>
                  <td>{r.drift_days} days</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

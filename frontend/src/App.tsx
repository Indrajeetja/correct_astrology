import { useState } from "react";
import {
  getCorrection, getChart,
  type BirthForm, type CorrectionResult, type Chart, type GeoResult,
} from "./api";
import { SouthChart } from "./components/SouthChart";
import { PlaceInput } from "./components/PlaceInput";
import { ReportPanel } from "./components/Report";
import { ThreeLucks } from "./components/ThreeLucks";
import { AccountBar } from "./components/AccountBar";
import { Chat } from "./components/Chat";

const SEED: BirthForm = {
  name: "Seed Native",
  local_datetime: "1990-08-15T07:45:30",
  place: "Mumbai, India",
  ayanamsa: "corrected",
};

const DISCLAIMER =
  "Astrology is not scientifically validated. This tool is for cultural, educational " +
  "and entertainment exploration. The “Corrected” model is a specific precession-based " +
  "reinterpretation — distinct from mainstream Jyotish and not established science.";

export default function App() {
  const [form, setForm] = useState<BirthForm>(SEED);
  const [corr, setCorr] = useState<CorrectionResult | null>(null);
  const [charts, setCharts] = useState<{ tropical: Chart; sidereal: Chart } | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [geo, setGeo] = useState<GeoResult | null>(null);
  const [geoErr, setGeoErr] = useState<string | null>(null);

  const set = <K extends keyof BirthForm>(k: K, v: BirthForm[K]) =>
    setForm((f) => ({ ...f, [k]: v }));

  // PlaceInput resolves the chosen/typed location; store its coordinates in the
  // form so Compute reuses them (no extra geocode/Google call on submit).
  const onResolve = (g: GeoResult | null, err: string | null) => {
    setGeo(g);
    setGeoErr(err);
    setForm((f) => ({
      ...f,
      latitude: g?.latitude ?? null,
      longitude: g?.longitude ?? null,
      tz_name: g?.timezone ?? null,
    }));
  };

  async function run() {
    setLoading(true);
    setError(null);
    try {
      const [c, ch] = await Promise.all([getCorrection(form), getChart(form)]);
      setCorr(c.correction);
      setCharts({ tropical: ch.tropical, sidereal: ch.sidereal });
    } catch (e) {
      setError(String(e));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <AccountBar />
      <header>
        <h1>Siddhanta <span className="accent">Corrected</span></h1>
        <p className="tagline">
          Traditional (Aries = 1st, fixed) vs. precession-corrected
          (vernal-equinox-anchored) Vedic charts, side by side.
        </p>
      </header>

      <section className="card form">
        <div className="grid">
          <label>Name<input value={form.name} onChange={(e) => set("name", e.target.value)} /></label>
          <label>Birth date &amp; time (to the second)
            <input type="datetime-local" step={1} value={form.local_datetime}
                   onChange={(e) => set("local_datetime", e.target.value)} /></label>
          <label>Place of birth
            <PlaceInput value={form.place}
                        onChange={(v) => set("place", v)}
                        onResolve={onResolve} /></label>
          <label>Ayanamsa
            <select value={form.ayanamsa} onChange={(e) => set("ayanamsa", e.target.value)}>
              <option value="corrected">Corrected (re-anchored)</option>
              <option value="lahiri">Lahiri</option>
              <option value="raman">Raman</option>
              <option value="kp">KP</option>
            </select></label>
        </div>
        <p className="geo-preview">
          {geo
            ? `📍 ${geo.display} · ${geo.latitude}, ${geo.longitude} · ${geo.timezone}`
              + (geo.source === "google" ? "  (via Google Maps)" : "")
            : geoErr
              ? `⚠ ${geoErr}`
              : "Enter a place; coordinates & timezone are resolved automatically."}
        </p>
        <button onClick={run} disabled={loading || !geo}>
          {loading ? "Computing…" : "Compute corrected chart"}
        </button>
        {error && <p className="error">{error}</p>}
      </section>

      <Chat form={form} />

      {corr && (
        <>
          <AgeBanner corr={corr} />
          <MokshaCard corr={corr} />
          <HouseLordDiff corr={corr} />
          {charts && (
            <section className="card">
              <h2>D1 Rasi (sidereal · South Indian)</h2>
              <div className="charts-row">
                <SouthChart chart={charts.sidereal} title="Sidereal" />
                <SouthChart chart={charts.tropical} title="Tropical" />
              </div>
            </section>
          )}
          <p className="summary">{corr.summary}</p>
          <ReportPanel form={form} />
          <ThreeLucks form={form} />
        </>
      )}

      <footer className="disclaimer">{DISCLAIMER}</footer>
    </div>
  );
}

function AgeBanner({ corr }: { corr: CorrectionResult }) {
  const a = corr.age;
  const pct = a.percent_through_sign;
  return (
    <section className="card age">
      <h2>You are here · the current Age</h2>
      <div className="age-track">
        <span className="age-from">{a.sign_name} ({a.ruling_planet})</span>
        <div className="bar"><div className="bar-fill" style={{ width: `${pct}%` }} /></div>
        <span className="age-to">{a.next_sign_name} ({a.next_ruling_planet})</span>
      </div>
      <p>
        The vernal equinox sits in sidereal <b>{a.sign_name}</b>,
        {" "}{pct.toFixed(1)}% of the way toward <b>{a.next_sign_name}</b>
        {" "}— about {corr.drift.drift_degrees.toFixed(1)}° of drift since the
        {" "}~{corr.drift.reference_epoch_ce} CE Siddhanta correction.
      </p>
    </section>
  );
}

function MokshaCard({ corr }: { corr: CorrectionResult }) {
  const m = corr.moksha;
  return (
    <section className="card moksha">
      <h2>Moksha-karaka shift {m.changed && <span className="pill">changed</span>}</h2>
      <div className="delta">
        <div className="side trad">
          <div className="planet">{m.traditional_karaka}</div>
          <div className="meta">12th house · {m.traditional_sign}</div>
          <div className="label">Traditional</div>
        </div>
        <div className="arrow">→</div>
        <div className="side corr">
          <div className="planet">{m.corrected_karaka}</div>
          <div className="meta">12th house · {m.corrected_sign}</div>
          <div className="label">Corrected</div>
        </div>
      </div>
      <p>{m.explanation}</p>
    </section>
  );
}

function HouseLordDiff({ corr }: { corr: CorrectionResult }) {
  return (
    <section className="card">
      <h2>House lords · Traditional vs Corrected</h2>
      <p className="sub">
        Kalapurusha 1st house re-anchored from <b>{corr.traditional_first_sign}</b>
        {" "}to <b>{corr.corrected_first_sign}</b>.
      </p>
      <table className="diff">
        <thead>
          <tr><th>House</th><th>Theme</th>
            <th>Trad. sign</th><th>Trad. lord</th>
            <th>Corr. sign</th><th>Corr. lord</th></tr>
        </thead>
        <tbody>
          {corr.house_lords.map((r) => (
            <tr key={r.house} className={r.changed ? "row-changed" : ""}>
              <td>{r.house}</td>
              <td className="theme">{r.theme}</td>
              <td>{r.traditional_sign}</td>
              <td>{r.traditional_lord}</td>
              <td>{r.corrected_sign}</td>
              <td className={r.changed ? "lord-changed" : ""}>{r.corrected_lord}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

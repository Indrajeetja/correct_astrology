import { useEffect, useRef, useState } from "react";
import { suggestPlaces, geocode, type GeoResult } from "../api";

/**
 * Worldwide place autocomplete. Offline city DB populates suggestions instantly;
 * Google Places fills the long tail when configured. Calls `onResolve` with the
 * chosen/typed location's coordinates (resolving Google picks on selection).
 */
export function PlaceInput({
  value, onChange, onResolve,
}: {
  value: string;
  onChange: (v: string) => void;
  onResolve: (geo: GeoResult | null, err: string | null) => void;
}) {
  const [suggestions, setSuggestions] = useState<GeoResult[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const skipNext = useRef(false);  // don't re-suggest right after a pick
  const box = useRef<HTMLDivElement>(null);

  // Debounced suggestions as the user types.
  useEffect(() => {
    if (skipNext.current) { skipNext.current = false; return; }
    const q = value.trim();
    onResolve(null, null);
    if (q.length < 2) { setSuggestions([]); setOpen(false); return; }
    const id = setTimeout(() => {
      suggestPlaces(q)
        .then((r) => { setSuggestions(r.suggestions); setOpen(true); setActive(-1); })
        .catch(() => setSuggestions([]));
    }, 250);
    return () => clearTimeout(id);
  }, [value]);

  // Close on outside click.
  useEffect(() => {
    const h = (e: MouseEvent) => {
      if (box.current && !box.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", h);
    return () => document.removeEventListener("mousedown", h);
  }, []);

  async function pick(s: GeoResult) {
    skipNext.current = true;
    onChange(s.display);
    setOpen(false);
    setSuggestions([]);
    if (s.latitude != null && s.longitude != null && s.timezone) {
      onResolve(s, null);               // offline pick — already resolved
    } else {
      try { onResolve(await geocode(s.display), null); }  // Google pick → resolve
      catch (e) { onResolve(null, String((e as Error).message)); }
    }
  }

  function onKey(e: React.KeyboardEvent) {
    if (!open || !suggestions.length) return;
    if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => Math.min(a + 1, suggestions.length - 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
    else if (e.key === "Enter" && active >= 0) { e.preventDefault(); pick(suggestions[active]); }
    else if (e.key === "Escape") setOpen(false);
  }

  return (
    <div className="place-input" ref={box}>
      <input value={value} placeholder="Start typing a city…" autoComplete="off"
             onChange={(e) => onChange(e.target.value)}
             onFocus={() => suggestions.length && setOpen(true)}
             onKeyDown={onKey} />
      {open && suggestions.length > 0 && (
        <ul className="suggestions">
          {suggestions.map((s, i) => (
            <li key={`${s.display}-${i}`}
                className={i === active ? "active" : ""}
                onMouseDown={(e) => { e.preventDefault(); pick(s); }}>
              <span>{s.display}</span>
              {s.source === "google" && <span className="src">Google</span>}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

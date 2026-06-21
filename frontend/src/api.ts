// Thin typed client for the Siddhanta Corrected backend.

export interface BirthForm {
  name: string;
  local_datetime: string; // "YYYY-MM-DDTHH:mm:ss"
  place: string;          // geocoded to lat/lon/timezone on the server
  ayanamsa: string;
  // optional overrides (not used by the place-only UI)
  tz_name?: string | null;
  latitude?: number | null;
  longitude?: number | null;
}

export interface GeoResult {
  place: string; country: string; latitude: number; longitude: number;
  timezone: string; display: string; source?: "offline" | "google";
}
export const geocode = (q: string) =>
  apiFetch<GeoResult>(`/api/geocode?q=${encodeURIComponent(q)}`);

export const suggestPlaces = (q: string) =>
  apiFetch<{ suggestions: GeoResult[] }>(
    `/api/geocode/suggest?q=${encodeURIComponent(q)}`);

export interface HouseLordRow {
  house: number;
  theme: string;
  traditional_sign: string;
  traditional_lord: string;
  corrected_sign: string;
  corrected_lord: string;
  changed: boolean;
}

export interface CorrectionResult {
  age: {
    sign_name: string;
    ruling_planet: string;
    percent_through_sign: number;
    next_sign_name: string;
    next_ruling_planet: string;
    on_cusp: boolean;
  };
  drift: { drift_degrees: number; years_elapsed: number; reference_epoch_ce: number };
  traditional_first_sign: string;
  corrected_first_sign: string;
  house_lords: HouseLordRow[];
  moksha: {
    traditional_sign: string;
    traditional_karaka: string;
    corrected_sign: string;
    corrected_karaka: string;
    changed: boolean;
    explanation: string;
  };
  lagna: {
    traditional_sign: string;
    traditional_lord: string;
    corrected_sign: string;
    corrected_lord: string;
    changed: boolean;
  };
  native_overlay: {
    planet: string;
    sign: string;
    traditional_kalapurusha_house: number;
    corrected_kalapurusha_house: number;
    changed: boolean;
  }[];
  summary: string;
}

export interface PlacedBody {
  name: string;
  sign: string;
  degree_in_sign: number;
  house: number;
  nakshatra: string;
  pada: number;
  retrograde: boolean;
}

export interface Chart {
  frame: string;
  ascendant_sign: string;
  ascendant_sign_index: number;
  bodies: Record<string, PlacedBody>;
}

const DISCLAIMER_KEY = "disclaimer";
const TOKEN_KEY = "sc_token";

export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (t: string | null) =>
  t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY);

function authHeaders(): Record<string, string> {
  const t = getToken();
  return t ? { Authorization: `Bearer ${t}` } : {};
}

export async function apiFetch<T>(path: string, opts: RequestInit = {}): Promise<T> {
  const res = await fetch(path, {
    ...opts,
    headers: { "content-type": "application/json", ...authHeaders(), ...(opts.headers || {}) },
  });
  if (!res.ok) {
    const text = await res.text();
    let detail = text;
    try { detail = JSON.parse(text).detail ?? text; } catch { /* keep text */ }
    throw new ApiError(res.status, detail);
  }
  return res.json();
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function post<T>(path: string, body: BirthForm): Promise<T & { disclaimer: string }> {
  const res = await fetch(path, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const text = await res.text();
    let detail = text;
    try {
      const j = JSON.parse(text);
      // FastAPI: 400 -> {detail: "..."}; 422 -> {detail: [{msg, loc}, ...]}
      detail = Array.isArray(j.detail)
        ? j.detail.map((d: { msg: string; loc?: string[] }) =>
            `${d.loc?.slice(1).join(".") ?? ""}: ${d.msg}`).join("; ")
        : (j.detail ?? text);
    } catch { /* keep raw text */ }
    throw new ApiError(res.status, detail);
  }
  return res.json();
}

// --- Auth -------------------------------------------------------------------
export interface AuthUser { id: number; email: string; name: string; balance_paise: number; }

export const requestOtp = (email: string, name: string) =>
  apiFetch<{ sent: boolean; dev_otp?: string }>("/api/auth/request-otp", {
    method: "POST", body: JSON.stringify({ email, name }),
  });

export const verifyOtp = (email: string, code: string) =>
  apiFetch<{ token: string; user: AuthUser; new_user: boolean }>("/api/auth/verify-otp", {
    method: "POST", body: JSON.stringify({ email, code }),
  });

export const fetchMe = () => apiFetch<AuthUser>("/api/auth/me");

// --- Wallet -----------------------------------------------------------------
export interface WalletState {
  balance_paise: number; currency: string; razorpay_enabled: boolean;
  transactions: { amount_paise: number; kind: string; description: string; created_at: string }[];
}
export const fetchWallet = () => apiFetch<WalletState>("/api/wallet");
export const topup = (amount_rupees: number) =>
  apiFetch<{ mock: boolean; order_id: string; razorpay_key_id?: string; amount_paise: number; currency: string }>(
    "/api/wallet/topup", { method: "POST", body: JSON.stringify({ amount_rupees }) });
export const confirmPayment = (p: { order_id: string; razorpay_payment_id?: string; razorpay_signature?: string }) =>
  apiFetch<{ balance_paise: number }>("/api/wallet/confirm", {
    method: "POST", body: JSON.stringify(p) });

// --- Chat -------------------------------------------------------------------
export interface ChatStatus {
  session_id: number; status: string; elapsed_seconds: number; free_seconds: number;
  billable_seconds: number; charged_paise: number; rate_paise_per_min: number;
  balance_paise: number; can_chat: boolean;
}
export interface ChatStart {
  session_id: number; free_seconds: number; rate_paise_per_min: number;
  currency: string; llm_available: boolean; greeting: string; status: ChatStatus;
}
export const startChat = (b: BirthForm) =>
  apiFetch<ChatStart>("/api/chat/start", { method: "POST", body: JSON.stringify(b) });
export const sendChat = (sid: number, content: string) =>
  apiFetch<{ reply: string; status: ChatStatus }>(`/api/chat/${sid}/message`, {
    method: "POST", body: JSON.stringify({ content }) });
export const chatStatus = (sid: number) => apiFetch<ChatStatus>(`/api/chat/${sid}/status`);
export const endChat = (sid: number) =>
  apiFetch<ChatStatus>(`/api/chat/${sid}/end`, { method: "POST" });

export const getCorrection = (b: BirthForm) =>
  post<{ correction: CorrectionResult }>("/api/correction", b);

export const getChart = (b: BirthForm) =>
  post<{ tropical: Chart; sidereal: Chart }>("/api/chart", b);

export interface ReportSection {
  key: string;
  title: string;
  text: string;
  evidence: string[];
  findings: { statement: string; tradition: string; confidence: number }[];
  knowledge: string[];
}

export interface Report {
  name: string;
  llm_used: boolean;
  model: string | null;
  sections: ReportSection[];
  forecast_rows: { mahadasha: string; bhukti: string; start: string; end: string }[];
  all_findings: {
    id: string; statement: string; tradition: string; confidence: number;
  }[];
  disclaimer: string;
}

export const getInterpretStatus = () =>
  fetch("/api/interpret/status").then((r) => r.json()) as Promise<{
    llm_available: boolean;
    model: string;
  }>;

export const getReport = (b: BirthForm) =>
  post<{ report: Report }>("/api/interpret", b);

// --- Phase 3: Three Lucks ---------------------------------------------------
export interface MandalaCell {
  index: number; row: number; col: number;
  direction: string; hexagram_number: number; hexagram: string;
}
export interface EarthLuck {
  birth_nadi_cell: { nadi_index: number; direction: string;
    hexagram_number: number; hexagram: string };
  mandala: MandalaCell[];
  floor_plan: {
    placements: { direction: string; function: string; status: string; note: string }[];
    afflicted_directions: string[];
    flags: string[];
  };
  skdg_reference: string;
}
export const getEarthLuck = (b: BirthForm & { floor_plan: Record<string, string> }) =>
  post<EarthLuck>("/api/earth-luck", b as unknown as BirthForm);

export interface AscendantLuck {
  child: { name: string; ascendant: string; fifth_house_sign: string; fifth_lord: string };
  parents: {
    summary: { name: string; ascendant: string; fifth_house_sign: string; fifth_lord: string };
    resonances: string[]; resonance_count: number;
  }[];
  total_resonances: number;
  verdict: string;
}
export async function getAscendantLuck(child: BirthForm, parents: BirthForm[]) {
  const res = await fetch("/api/ascendant-luck", {
    method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ child, parents }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json() as Promise<AscendantLuck>;
}

export interface CalendarCorrection {
  year: number;
  ayanamsa_degrees: number;
  true_vernal_equinox: string;
  mesha_sankranti_vishu: string;
  drift_days: number;
  true_samvatsara_start: string;
  explanation: string;
  projected_drift: { year: number; ayanamsa_degrees: number;
    mesha_sankranti: string; drift_days: number; projected: boolean }[];
}
export const getCalendarCorrection = (year: number, ayanamsa: string) =>
  fetch(`/api/calendar-correction?year=${year}&ayanamsa=${ayanamsa}`)
    .then((r) => r.json()) as Promise<CalendarCorrection>;

export { DISCLAIMER_KEY };

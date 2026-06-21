# Siddhanta Corrected

A precession-corrected Vedic astrology engine. Its defining feature is a
**Correction Engine**: where conventional Jyotish anchors the Kalapurusha
(cosmic-man) chart to **Aries = 1st house** with a fixed ayanamsa, this app
re-anchors the 1st house to the **sidereal sign the tropical vernal equinox
currently occupies** and shows how that shift changes house lords,
significators and interpretation.

Everything is presented as **two parallel views** — **Traditional
(uncorrected)** and **Corrected (precession-aligned)** — with the deltas
highlighted.

> ⚠️ **Read [DISCLAIMER.md](DISCLAIMER.md).** Astrology is not scientifically
> validated; this is for cultural/educational/entertainment use. The
> "Correction" model is a *specific precession-based reinterpretation*, distinct
> from mainstream Jyotish and not established science. The astronomy is real;
> the interpretation is a thesis.

---

## What's implemented (Phase 1 + early Phase 2)

| Area | Status |
| --- | --- |
| Swiss Ephemeris engine (tropical + sidereal), nodes, ascendant, whole-sign houses | ✅ |
| Selectable ayanamsa: Lahiri / Raman / KP / **Corrected** | ✅ |
| "Current Age" — which sidereal sign the vernal equinox occupies, % to next | ✅ |
| **Correction Engine** — re-anchored house lords + **moksha-karaka Jupiter → Saturn** diff | ✅ |
| D1 / D9 / D60 divisional charts | ✅ |
| Twins mode (30s flips D60, not Nakshatra / D1) | ✅ |
| Vimshottari Dasha / Bhukti timeline | ✅ |
| React diff UI (Age banner, Moksha card, house-lord table, South-Indian chart) | ✅ |
| **Interpretation engine** — facts → rule engine → knowledge retrieval → Claude synthesis → report | ✅ |
| Explainable reports (Personality / Career / Finance / Forecast / Actions …) with per-section evidence | ✅ |
| **Three Lucks (Phase 3)** — Earth-luck Vastu/Nadi mandala, Ascendant-luck parents' comparison | ✅ |
| **Calendar Correction / True Samvatsara** — festival-vs-equinox drift + future projection | ✅ |
| **Accounts & billing** — email-OTP login (JWT), wallet, Razorpay top-up, metered AI chat | ✅ |
| Unit tests vs. published ephemeris/ayanamsa values + reasoning + Phase 3 + auth/billing | ✅ (42 tests) |
| Phase 2 extras (Ages module UI, North-Indian wheel), geocoding, transit module | ⏳ planned |

The marquee result, computed live for today (2026):

> The vernal equinox sits in sidereal **Pisces**, ~81% toward **Aquarius**
> (~21° of drift since the ~500 CE correction). Re-anchoring the Kalapurusha
> 1st house from Aries to Pisces changes **11 of 12** house lords. Most
> consequentially the **moksha-karaka shifts Jupiter → Saturn** (the 12th /
> liberation house moves from Pisces to Aquarius — both Saturn-side).

---

## Input — place only

Enter a city (e.g. "Mumbai, India") and the server resolves latitude,
longitude, and IANA timezone **offline** via `geonamescache` (bundled city DB) +
`timezonefinder` — no network, no paid API. `GET /api/geocode?q=<place>` powers
the live preview in the form. Explicit `latitude`/`longitude`/`tz_name` still
override if supplied. Bad places return a clean 404; out-of-range birth years a
clean 422.

**Google Maps fallback (optional).** Small towns the offline DB lacks can be
resolved via the Google Geocoding API — set `GOOGLE_MAPS_API_KEY` to enable it.
It's a **paid API**, so it's used *only when the offline lookup misses*, the key
stays **server-side**, and the timezone is still derived offline (no Google Time
Zone calls). Without the key the app is offline-only. The form preview labels
Google-resolved places "(via Google Maps)".

## Architecture

```
backend/                 FastAPI + pyswisseph
  app/core/
    constants.py         signs, lords, nakshatras, karakas, dasha sequence
    ephemeris.py         Swiss Ephemeris wrapper (the only swe-aware module)
    ayanamsa.py          precession, "current Age", corrected anchor
    chart.py             D1 chart assembly
    divisional.py        D9 / D60 vargas
    correction.py        ⭐ the Correction Engine (Traditional vs Corrected diff)
    dasha.py             Vimshottari Mahadasha / Bhukti
    vastu.py             Phase 3: Vastu Purusha Mandala + 64-nadi Earth-luck
    relatives.py         Phase 3: parents' Ascendant-luck comparison
    calendar_tool.py     Phase 3: festival drift / True Samvatsara
  app/reasoning/         interpretation layer (rule-based + LLM)
    facts.py             deterministic, explainable fact extraction
    rules.py             forward-chaining rule engine (Vedic/KP/Nadi/Lal Kitab/Numerology)
    knowledge.py         tag-overlap knowledge retriever (swappable for a vector DB)
    llm.py               Claude (claude-opus-4-8) wrapper, adaptive thinking, graceful fallback
    orchestrator.py      facts → rules → retrieval → synthesis → sectioned report
    report.py            Markdown renderer with explainability appendix
  app/auth/              email-OTP + JWT (security.py, deps.py)
  app/services/          wallet.py, payments.py (Razorpay/mock), chat_billing.py
  app/db.py · config.py  SQLite engine + env config
  app/api/routes.py      /age /chart /correction /divisional /twins /dasha /interpret
  app/api/auth_routes.py · wallet_routes.py · chat_routes.py   accounts/wallet/chat
  tests/                 accuracy + correction + D60 + reasoning + auth/billing
frontend/                React + TypeScript + Vite; SVG South-Indian wheel
```

**Ephemeris data:** by default the engine uses the built-in **Moshier**
ephemeris (`FLG_MOSEPH`) — no data files, fully offline, ~arc-second accuracy
for modern dates. For sub-arc-second precision, download the Swiss Ephemeris
data files and set `SWE_EPHE_PATH`. pyswisseph is **AGPL / Swiss Ephemeris
dual-licensed** — review licensing before commercial distribution.

---

## Run it locally

### Prerequisites
- Python 3.11+ and Node 18+.

### Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
# API docs at http://localhost:8000/docs
```

> **macOS build note:** if `pip install pyswisseph` fails with
> `'cstring' file not found`, your Command Line Tools clang can't find libc++.
> Fix it for the build:
> ```bash
> export CPLUS_INCLUDE_PATH="$(xcrun --show-sdk-path)/usr/include/c++/v1"
> pip install pyswisseph
> ```
> `backend/scripts/setup.sh` does this automatically.

### Frontend
```bash
cd frontend
npm install
npm run dev          # http://localhost:5173  (proxies /api -> :8000)
```

### Tests
```bash
cd backend && python -m pytest      # 19 passed
```

### Docker
```bash
docker compose up --build           # backend :8000, frontend :5173
```

### Seed example
`backend/seed/example_chart.json` is a ready-to-POST birth record
(Mumbai, 1990-08-15 07:45:30 IST):
```bash
curl -X POST localhost:8000/api/correction \
  -H 'content-type: application/json' \
  -d @backend/seed/example_chart.json
```

---

## API quick reference

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | liveness + swe version |
| GET | `/api/geocode?q=` | offline place → lat/lon/timezone |
| GET | `/api/age?ayanamsa=corrected` | current precessional Age |
| POST | `/api/chart` | D1 in tropical + sidereal frames |
| POST | `/api/correction` | ⭐ Traditional-vs-Corrected diff |
| POST | `/api/divisional` | D1 / D9 / D60 placements |
| POST | `/api/twins` | D60 time-sensitivity comparison |
| POST | `/api/dasha` | Vimshottari Mahadasha / Bhukti timeline |
| GET | `/api/interpret/status` | whether Claude synthesis is configured |
| POST | `/api/interpret` | ⭐ full explainable report (`format: json` or `markdown`) |
| POST | `/api/earth-luck` | Vastu Purusha Mandala + 64-nadi overlay + floor-plan audit |
| POST | `/api/ascendant-luck` | child vs parents' 5th-house lineage resonance |
| GET | `/api/calendar-correction` | festival drift vs true equinox + future projection |
| POST | `/api/auth/request-otp` · `/verify-otp` · GET `/me` | email-OTP login → JWT |
| GET `/api/wallet` · POST `/wallet/topup` · `/wallet/confirm` | balance, top-up (Razorpay/mock), confirm |
| POST `/api/chat/start` · `/{id}/message` · `/{id}/end` · GET `/{id}/status` | metered AI chat |

---

## Interpretation engine (rule-based + LLM)

The report pipeline is layered so the LLM never invents chart claims:

1. **Facts** ([facts.py](backend/app/reasoning/facts.py)) — deterministic,
   verifiable observations from the ephemeris-backed chart, correction, and dasha.
2. **Rules** ([rules.py](backend/app/reasoning/rules.py)) — a forward-chaining
   engine turns facts into **Findings**, each carrying its source tradition
   (Vedic / KP / Nadi / Lal Kitab / Numerology / Dasha), a confidence, and the
   ids of the facts that fired it.
3. **Retrieval** ([knowledge.py](backend/app/reasoning/knowledge.py)) — a local,
   tag-overlap knowledge base (the seam where a vector DB drops in later).
4. **Synthesis** ([llm.py](backend/app/reasoning/llm.py)) — Claude
   (`claude-opus-4-8`, adaptive thinking) narrates **only** the supplied findings
   + knowledge. Output is grounded and explainable; the UI's "Why?" toggle shows
   the findings behind every section.

**No key? Still works.** Without `ANTHROPIC_API_KEY` the pipeline falls back to
deterministic, rule-assembled text — the whole app runs offline. To enable
Claude synthesis:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
# then POST /api/interpret with "use_llm": true (default)
```

Sections produced: Personality, Relationships, Career, Financial Themes, Life
Challenges, Opportunity Periods, Risk Periods, Month-by-Month Forecast, Action
Recommendations — plus an upcoming-periods timeline and an evidence appendix.

---

## Accounts, wallet & metered chat

A production auth/billing layer (SQLite via SQLModel; swap `DATABASE_URL` for
Postgres in prod):

- **Login** — passwordless **email OTP**. `request-otp` emails a 6-digit code
  (or logs/returns it in dev); `verify-otp` creates the user on first sign-in and
  issues a **JWT**. SMTP is optional — without it, dev mode returns the code so
  you can test locally.
- **Wallet** — balance (in paise) + a transaction ledger. Top-up via
  **Razorpay** when `RAZORPAY_KEY_ID/SECRET` are set (real checkout + HMAC
  signature verification); otherwise a **mock** provider credits instantly so the
  flow runs offline. Same interface either way.
- **Metered AI chat** — a Claude-powered astrologer grounded in the user's chart
  (facts + findings as context). **First 60 seconds free, then ₹10/min** debited
  from the wallet (wall-clock, idempotent metering; configurable via
  `CHAT_RATE_PAISE_PER_MIN` / `CHAT_FREE_SECONDS`). The session **cuts off** when
  the balance can't cover the next minute. Falls back to grounded rule-based
  replies when no `ANTHROPIC_API_KEY` is set.

> **Production checklist:** set a strong `JWT_SECRET`, `DEV_RETURN_OTP=false`,
> configure SMTP, set live Razorpay keys, and move `DATABASE_URL` to Postgres.

## The Three Lucks (Phase 3)

- **Heaven Luck** — the planetary/nakshatra chart (Phases 1–2).
- **Earth Luck** ([vastu.py](backend/app/core/vastu.py)) — the 8×8 = 64-pada
  Vastu Purusha Mandala, each cell mapped to one of the 64 I Ching hexagrams
  (the Xuan Kong Da Gua / Flying-Star lineage). The birth's time-of-day maps onto
  the 64 nadi divisions → a mandala cell → a compass direction; a floor plan
  (direction → room) is audited against classical Vastu rules and flagged if the
  birth cell sits over an afflicted room (toilet/kitchen).
- **Ascendant Luck** ([relatives.py](backend/app/core/relatives.py)) — the
  child's chart vs each parent's chart, focused on the 5th house (progeny,
  inherited merit) and Jupiter, surfacing lineage resonances.
- **Calendar Correction** ([calendar_tool.py](backend/app/core/calendar_tool.py))
  — the drift between Vishu / Mesha Sankranti (Sun → *sidereal* Aries) and the
  true vernal equinox (Sun → *tropical* Aries) — ~24 days today, equal to the
  ayanamsa — plus a "True Samvatsara" anchored to the real equinox and an
  analytical projection showing the festival sliding ~Apr 14 → ~May 11 over the
  next two millennia.

## Roadmap

- **Phase 2 extras:** Ages reference timeline UI, North-Indian wheel, scrollable
  dasha timeline.
- **Interpretation layer:** expand the rule set / knowledge base, add a vector-DB
  retriever, cache LLM sections.
- **Other:** offline geocoding (place name → lat/lon/tz), a dedicated transit
  module.
```

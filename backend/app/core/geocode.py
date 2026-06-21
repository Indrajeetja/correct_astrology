"""Place → latitude/longitude/timezone resolution.

Offline-first: the bundled `geonamescache` city database + `timezonefinder`
polygons (no network, no paid API). When the offline DB can't find a place AND
a Google Maps key is configured, it falls back to the Google Geocoding API for
the coordinates, then still derives the timezone offline via `timezonefinder`
(so no extra Google Time Zone call). The Google key stays server-side.
"""
from __future__ import annotations

import functools

from .. import config


@functools.lru_cache(maxsize=1)
def _index():
    import geonamescache
    gc = geonamescache.GeonamesCache()
    cities = gc.get_cities()
    by_name: dict[str, list] = {}
    for c in cities.values():
        by_name.setdefault(c["name"].lower(), []).append(c)
    # country name -> ISO code, for "City, Country" disambiguation
    countries = gc.get_countries()
    name_to_code = {v["name"].lower(): code for code, v in countries.items()}
    return by_name, name_to_code


@functools.lru_cache(maxsize=1)
def _tf():
    from timezonefinder import TimezoneFinder
    return TimezoneFinder()


def _tz_for(lat: float, lon: float) -> str:
    return _tf().timezone_at(lat=lat, lng=lon) or "UTC"


def _offline_resolve(query: str) -> dict:
    by_name, name_to_code = _index()
    parts = [p.strip() for p in query.split(",") if p.strip()]
    city = parts[0].lower()
    candidates = by_name.get(city, [])

    if len(parts) > 1:
        hint = parts[1].lower()
        code = name_to_code.get(hint, hint.upper())
        filtered = [c for c in candidates if c["countrycode"] == code]
        candidates = filtered or candidates

    if not candidates:
        raise ValueError(f"offline DB has no match for '{query}'")

    best = max(candidates, key=lambda c: c.get("population", 0))
    lat, lon = float(best["latitude"]), float(best["longitude"])
    return {
        "place": best["name"], "country": best["countrycode"],
        "latitude": round(lat, 4), "longitude": round(lon, 4),
        "timezone": _tz_for(lat, lon),
        "display": f"{best['name']}, {best['countrycode']}", "source": "offline",
    }


def _google_resolve(query: str) -> dict:
    import httpx
    r = httpx.get(
        "https://maps.googleapis.com/maps/api/geocode/json",
        params={"address": query, "key": config.GOOGLE_MAPS_API_KEY},
        timeout=8.0,
    )
    data = r.json()
    status = data.get("status")
    if status != "OK" or not data.get("results"):
        if status == "ZERO_RESULTS":
            raise ValueError(f"Could not find '{query}'. Try a fuller address.")
        raise ValueError(f"Google geocoding error ({status}).")
    res = data["results"][0]
    loc = res["geometry"]["location"]
    lat, lon = float(loc["lat"]), float(loc["lng"])
    country = next((c["short_name"] for c in res.get("address_components", [])
                    if "country" in c.get("types", [])), "")
    return {
        "place": res.get("formatted_address", query), "country": country,
        "latitude": round(lat, 4), "longitude": round(lon, 4),
        "timezone": _tz_for(lat, lon),
        "display": res.get("formatted_address", query), "source": "google",
    }


def _google_autocomplete(query: str, limit: int) -> list:
    import httpx
    try:
        r = httpx.get(
            "https://maps.googleapis.com/maps/api/place/autocomplete/json",
            params={"input": query, "types": "(cities)",
                    "key": config.GOOGLE_MAPS_API_KEY},
            timeout=8.0,
        )
        preds = r.json().get("predictions", [])
    except Exception:
        return []
    out = []
    for p in preds[:limit]:
        desc = p.get("description", "")
        out.append({"place": desc, "country": "", "latitude": None,
                    "longitude": None, "timezone": None, "display": desc,
                    "source": "google"})  # coords resolved on select
    return out


def suggest(query: str, limit: int = 8) -> list:
    """Autocomplete suggestions. Offline city DB first (instant, worldwide);
    Google Places predictions fill the remainder when a key is configured."""
    q = (query or "").strip().lower()
    if len(q) < 2:
        return []
    by_name, _ = _index()
    ranked = []  # (rank, -population, city)
    for name_l, cities in by_name.items():
        if name_l.startswith(q):
            rank = 0
        elif q in name_l:
            rank = 1
        else:
            continue
        for c in cities:
            ranked.append((rank, -c.get("population", 0), c))
    ranked.sort(key=lambda t: (t[0], t[1]))

    out, seen = [], set()
    for _, _, c in ranked:
        key = (c["name"], c["countrycode"])
        if key in seen:
            continue
        seen.add(key)
        lat, lon = float(c["latitude"]), float(c["longitude"])
        out.append({
            "place": c["name"], "country": c["countrycode"],
            "latitude": round(lat, 4), "longitude": round(lon, 4),
            "timezone": _tz_for(lat, lon),
            "display": f"{c['name']}, {c['countrycode']}", "source": "offline",
        })
        if len(out) >= limit:
            break

    if config.google_geocoding_enabled() and len(out) < limit:
        out += _google_autocomplete(query, limit - len(out))
    return out


def resolve(query: str, allow_google: bool = True) -> dict:
    """Resolve a free-text place to coordinates + IANA timezone.

    Offline first; falls back to Google Maps when offline misses and a key is
    configured (and ``allow_google`` is True)."""
    if not query or not query.strip():
        raise ValueError("Enter a place, e.g. 'Mumbai' or 'Mumbai, India'.")
    try:
        return _offline_resolve(query)
    except ValueError:
        if allow_google and config.google_geocoding_enabled():
            return _google_resolve(query)
        raise ValueError(
            f"Could not find '{query}'. Try a larger nearby city, or "
            f"'City, Country'.")

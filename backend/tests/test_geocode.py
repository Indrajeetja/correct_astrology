"""Geocoding: offline resolution + gated Google fallback."""
import pytest

from app.core import geocode
from app import config


def test_offline_resolves_major_city():
    g = geocode.resolve("Mumbai")
    assert g["timezone"] == "Asia/Kolkata"
    assert g["source"] == "offline"
    assert abs(g["latitude"] - 19.07) < 0.2


def test_city_country_disambiguation():
    g = geocode.resolve("London, United Kingdom")
    assert g["timezone"] == "Europe/London"
    assert g["country"] == "GB"


def test_unknown_place_without_google_raises():
    # No GOOGLE_MAPS_API_KEY in tests → clean ValueError, no network call.
    assert not config.google_geocoding_enabled()
    with pytest.raises(ValueError, match="Could not find"):
        geocode.resolve("ZzzxqqplaceX")


def test_google_fallback_invoked_only_on_miss(monkeypatch):
    monkeypatch.setattr(config, "GOOGLE_MAPS_API_KEY", "test-key")
    calls = {"n": 0}

    def fake_google(query):
        calls["n"] += 1
        return {"place": query, "country": "XX", "latitude": 1.0,
                "longitude": 2.0, "timezone": "UTC", "display": query,
                "source": "google"}

    monkeypatch.setattr(geocode, "_google_resolve", fake_google)

    # Known city → offline, Google NOT called.
    assert geocode.resolve("Mumbai")["source"] == "offline"
    assert calls["n"] == 0

    # Unknown place → Google fallback used exactly once.
    g = geocode.resolve("ZzzxqqplaceX")
    assert g["source"] == "google"
    assert calls["n"] == 1

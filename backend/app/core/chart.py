"""Birth-chart assembly (D1 / Rasi) on top of the ephemeris geometry."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from . import constants as C
from . import ephemeris as E
from .ayanamsa import resolve_ayanamsa_id


@dataclass
class BirthData:
    name: str
    local_datetime: datetime   # naive civil time at the birth place
    tz_name: str               # IANA zone, e.g. "Asia/Kolkata"
    latitude: float
    longitude: float
    place: str = ""


@dataclass
class PlacedBody:
    name: str
    longitude: float
    sign_index: int
    sign: str
    degree_in_sign: float
    house: int                 # whole-sign house 1..12
    nakshatra: str
    nakshatra_index: int
    pada: int
    retrograde: bool


@dataclass
class Chart:
    birth: BirthData
    frame: str                 # "tropical" | "sidereal"
    ayanamsa_name: str
    ayanamsa: float
    julian_day_ut: float
    ascendant_longitude: float
    ascendant_sign_index: int
    bodies: dict = field(default_factory=dict)  # name -> PlacedBody

    @property
    def ascendant_sign(self) -> str:
        return C.SIGNS[self.ascendant_sign_index]


def _whole_sign_house(planet_sign: int, asc_sign: int) -> int:
    return (planet_sign - asc_sign) % 12 + 1


def build_chart(
    birth: BirthData, frame: str = "sidereal", ayanamsa_name: str = "lahiri"
) -> Chart:
    sidereal = frame == "sidereal"
    ayan_id = resolve_ayanamsa_id(ayanamsa_name) if sidereal else 0
    jd = E.to_julian_day_ut(birth.local_datetime, birth.tz_name)
    geo = E.build_geometry(jd, birth.latitude, birth.longitude, sidereal, ayan_id)

    asc_sign = C.sign_of(geo.ascendant)
    bodies: dict[str, PlacedBody] = {}
    for name, pos in geo.positions.items():
        nidx, nname, pada = C.nakshatra_of(pos.longitude)
        bodies[name] = PlacedBody(
            name=name,
            longitude=pos.longitude,
            sign_index=pos.sign_index,
            sign=C.SIGNS[pos.sign_index],
            degree_in_sign=round(pos.longitude - pos.sign_index * 30.0, 4),
            house=_whole_sign_house(pos.sign_index, asc_sign),
            nakshatra=nname,
            nakshatra_index=nidx,
            pada=pada,
            retrograde=pos.retrograde,
        )

    return Chart(
        birth=birth,
        frame=frame,
        ayanamsa_name=ayanamsa_name,
        ayanamsa=geo.ayanamsa,
        julian_day_ut=jd,
        ascendant_longitude=geo.ascendant,
        ascendant_sign_index=asc_sign,
        bodies=bodies,
    )


def birth_from_request(req) -> BirthData:
    """Build BirthData from a request, geocoding `place` when lat/lon/tz are
    omitted. Raises ValueError for an unresolvable place."""
    lat, lon, tz, place = req.latitude, req.longitude, req.tz_name, req.place
    if lat is None or lon is None or tz is None:
        from .geocode import resolve
        loc = resolve(place)
        lat = loc["latitude"] if lat is None else lat
        lon = loc["longitude"] if lon is None else lon
        tz = loc["timezone"] if tz is None else tz
        place = place or loc["display"]
    return BirthData(name=req.name, local_datetime=req.local_datetime,
                     tz_name=tz, latitude=lat, longitude=lon, place=place)


def house_sign_map(asc_sign_index: int) -> dict:
    """house number 1..12 -> sign index, for whole-sign houses."""
    return {h: (asc_sign_index + h - 1) % 12 for h in range(1, 13)}

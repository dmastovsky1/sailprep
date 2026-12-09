"""Sea state and tides: waves and currents from Open-Meteo Marine, tide times from NOAA CO-OPS.

https://open-meteo.com/en/docs/marine-weather-api
https://api.tidesandcurrents.noaa.gov/api/prod/
"""

from __future__ import annotations

import urllib.parse
from dataclasses import dataclass
from datetime import date, datetime

from .buoys import distance_km
from .forecast import JSON, Fetcher, http_get_json
from .models import BoatType, Venue

MARINE_URL = "https://marine-api.open-meteo.com/v1/marine"
TIDE_STATIONS_URL = (
    "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations.json?type=tidepredictions"
)
TIDES_URL = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"

MARINE_VARS = [
    "wave_height",
    "wave_period",
    "wave_direction",
    "ocean_current_velocity",
    "ocean_current_direction",
]
KMH_TO_KT = 0.539957

# Wave height (m) from which each kind of boat notices it: a heads-up, not a limit.
NOTABLE_WAVES_M = {BoatType.DINGHY: 1.0, BoatType.FOILER: 0.8, BoatType.KEELBOAT: 1.5}


@dataclass(frozen=True)
class SeaState:
    time: datetime
    wave_height_m: float | None
    wave_period_s: float | None
    wave_direction_deg: float | None
    current_kt: float | None
    current_direction_deg: float | None


@dataclass(frozen=True)
class Tide:
    time: datetime
    height_m: float
    high: bool


@dataclass(frozen=True)
class TideStation:
    id: str
    name: str
    latitude: float
    longitude: float


def build_marine_url(venue: Venue, first: date, last: date) -> str:
    params = {
        "latitude": venue.latitude,
        "longitude": venue.longitude,
        "hourly": ",".join(MARINE_VARS),
        "timezone": venue.timezone,
        "start_date": first.isoformat(),
        "end_date": last.isoformat(),
    }
    return f"{MARINE_URL}?{urllib.parse.urlencode(params)}"


def parse_marine(payload: JSON) -> list[SeaState]:
    """Hourly sea state; hours with neither waves nor current (inland water) are dropped."""
    h = payload.get("hourly") or {}
    cols = {v: h.get(v) or [] for v in MARINE_VARS}

    def at(var: str, i: int) -> float | None:
        values = cols[var]
        return values[i] if i < len(values) else None

    out = []
    for i, t in enumerate(h.get("time") or []):
        speed = at("ocean_current_velocity", i)
        state = SeaState(
            time=datetime.fromisoformat(t),
            wave_height_m=at("wave_height", i),
            wave_period_s=at("wave_period", i),
            wave_direction_deg=at("wave_direction", i),
            current_kt=None if speed is None else round(speed * KMH_TO_KT, 1),
            current_direction_deg=at("ocean_current_direction", i),
        )
        if state.wave_height_m is not None or state.current_kt is not None:
            out.append(state)
    return out


def get_sea_state(
    venue: Venue, first: date, last: date, fetch: Fetcher = http_get_json
) -> list[SeaState]:
    return parse_marine(fetch(build_marine_url(venue, first, last)))


def parse_tide_stations(payload: JSON) -> list[TideStation]:
    return [
        TideStation(str(s["id"]), s.get("name", ""), float(s["lat"]), float(s["lng"]))
        for s in payload.get("stations") or []
    ]


def nearest_tide_station(
    stations: list[TideStation], latitude: float, longitude: float, max_km: float = 30
) -> TideStation | None:
    best = min(
        stations,
        key=lambda s: distance_km(latitude, longitude, s.latitude, s.longitude),
        default=None,
    )
    if best and distance_km(latitude, longitude, best.latitude, best.longitude) <= max_km:
        return best
    return None


def build_tides_url(station: str, first: date, last: date) -> str:
    params = {
        "product": "predictions",
        "datum": "MLLW",
        "interval": "hilo",
        "units": "metric",
        "time_zone": "lst_ldt",  # station local time, matching the forecast hours
        "format": "json",
        "station": station,
        "begin_date": f"{first:%Y%m%d}",
        "end_date": f"{last:%Y%m%d}",
        "application": "sailprep",
    }
    return f"{TIDES_URL}?{urllib.parse.urlencode(params)}"


def parse_tides(payload: JSON) -> list[Tide]:
    return [
        Tide(datetime.strptime(p["t"], "%Y-%m-%d %H:%M"), round(float(p["v"]), 2), p["type"] == "H")
        for p in payload.get("predictions") or []
    ]


def get_tides(station: str, first: date, last: date, fetch: Fetcher = http_get_json) -> list[Tide]:
    """High and low water times for the days first to last, in the station's local time."""
    return parse_tides(fetch(build_tides_url(station, first, last)))


def clock(t: datetime) -> str:
    """'1:42 pm', or '2 pm' on the hour."""
    minutes = f":{t.minute:02d}" if t.minute else ""
    return f"{t.hour % 12 or 12}{minutes} {'am' if t.hour < 12 else 'pm'}"


def sea_heads_ups(
    boat_type: BoatType, window: list[SeaState], tides: list[Tide], start: datetime, end: datetime
) -> list[str]:
    """Time-anchored notes about the sea, in the same forecaster voice as the wind heads-ups."""
    notes = []
    limit = NOTABLE_WAVES_M[boat_type]
    if big := next((s for s in window if (s.wave_height_m or 0) >= limit), None):
        notes.append(
            f"From {clock(big.time)} waves are forecast at {big.wave_height_m:.1f} m, "
            "so it could be a wet, bumpy day."
        )
    if strong := next((s for s in window if (s.current_kt or 0) >= 1.5), None):
        notes.append(
            f"Around {clock(strong.time)} the current is forecast at {strong.current_kt:.1f} kt."
        )
    turns = [t for t in tides if start <= t.time <= end]
    if turns:
        listed = ", ".join(f"{'high' if t.high else 'low'} water at {clock(t.time)}" for t in turns)
        notes.append(f"During racing: {listed}.")
    return notes

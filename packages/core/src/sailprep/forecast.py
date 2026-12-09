"""Weather data from Open-Meteo (free, no API key).

https://open-meteo.com/en/docs
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterable
from datetime import date, datetime
from typing import Any

from .models import HourlyForecast, Venue

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"

HOURLY_VARS = [
    "wind_speed_10m",
    "wind_gusts_10m",
    "wind_direction_10m",
    "temperature_2m",
    "precipitation",
]

# Weather models a brief compares, by our short key and Open-Meteo's model name.
# HRRR only covers the US and runs 48 hours out; models with no data are dropped.
MODELS = {
    "gfs": "gfs_seamless",
    "ecmwf": "ecmwf_ifs025",
    "icon": "icon_seamless",
    "hrrr": "gfs_hrrr",
}
MODEL_NAMES = {"gfs": "GFS", "ecmwf": "ECMWF", "icon": "ICON", "hrrr": "HRRR"}

# Injected in tests so nothing touches the network.
JSON = dict[str, Any]
Fetcher = Callable[[str], JSON]


def http_get_json(url: str) -> JSON:
    req = urllib.request.Request(url, headers={"User-Agent": "sailprep/0.1"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data: JSON = json.load(resp)
        return data


def search_places(name: str, count: int = 5, fetch: Fetcher = http_get_json) -> list[Venue]:
    """Places matching a name, best match first, via Open-Meteo's geocoder."""
    url = f"{GEOCODE_URL}?{urllib.parse.urlencode({'name': name, 'count': count})}"
    venues = []
    for r in fetch(url).get("results") or []:
        label = ", ".join(p for p in (r.get("name"), r.get("admin1"), r.get("country")) if p)
        venues.append(Venue(label, r["latitude"], r["longitude"], r.get("timezone", "auto")))
    return venues


def geocode(name: str, fetch: Fetcher = http_get_json) -> Venue:
    """Resolve a place name to its best-matching Venue."""
    matches = search_places(name, count=1, fetch=fetch)
    if not matches:
        raise ValueError(f"Could not find a location named '{name}'")
    return matches[0]


def build_forecast_url(venue: Venue, day: date) -> str:
    params = {
        "latitude": venue.latitude,
        "longitude": venue.longitude,
        "hourly": ",".join(HOURLY_VARS),
        "wind_speed_unit": "kn",
        "timezone": venue.timezone,
        "start_date": day.isoformat(),
        "end_date": day.isoformat(),
    }
    return f"{FORECAST_URL}?{urllib.parse.urlencode(params)}"


def parse_hourly(payload: JSON, suffix: str = "") -> list[HourlyForecast]:
    h = payload["hourly"]
    speed, gust, direction, temp, rain = (h.get(v + suffix) or [] for v in HOURLY_VARS)
    return [
        HourlyForecast(
            time=datetime.fromisoformat(t),
            wind_speed_kt=speed[i],
            wind_gust_kt=gust[i] if gust[i] is not None else speed[i],
            wind_direction_deg=direction[i],
            temperature_c=temp[i] if temp[i] is not None else 0.0,
            precipitation_mm=rain[i] or 0.0,
        )
        for i, t in enumerate(h["time"])
        if i < len(speed) and speed[i] is not None and direction[i] is not None
    ]


def get_hourly(venue: Venue, day: date, fetch: Fetcher = http_get_json) -> list[HourlyForecast]:
    return parse_hourly(fetch(build_forecast_url(venue, day)))


def build_models_url(venue: Venue, first: date, last: date, models: Iterable[str] = MODELS) -> str:
    params = {
        "latitude": venue.latitude,
        "longitude": venue.longitude,
        "hourly": ",".join(HOURLY_VARS),
        "models": ",".join(MODELS[m] for m in models),
        "wind_speed_unit": "kn",
        "timezone": venue.timezone,
        "start_date": first.isoformat(),
        "end_date": last.isoformat(),
    }
    return f"{FORECAST_URL}?{urllib.parse.urlencode(params)}"


def parse_models(payload: JSON) -> dict[str, list[HourlyForecast]]:
    """Hourly forecasts per model from a multi-model response, skipping models with no data."""
    runs = {key: parse_hourly(payload, f"_{name}") for key, name in MODELS.items()}
    return {key: hours for key, hours in runs.items() if hours}


def get_models(
    venue: Venue, first: date, last: date, fetch: Fetcher = http_get_json
) -> dict[str, list[HourlyForecast]]:
    """Every model's hourly forecast for the days first to last, in one request."""
    return parse_models(fetch(build_models_url(venue, first, last)))

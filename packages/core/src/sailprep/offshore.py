"""Offshore passages: the forecast along a route at the time the boat is expected there.

Given waypoints, a departure time and an average boat speed, the route is sampled every few
hours of sailing. Each sample gets the multi-model consensus for its position and expected
time, and the passage is summarised by watch. As inshore, this is a forecast, not routing
advice: it never suggests a course, only what the weather is expected to do along the plan.
"""

from __future__ import annotations

import math
import urllib.parse
from dataclasses import dataclass
from datetime import datetime, timedelta

from .analysis import circular_mean, compass
from .blend import consensus, spread
from .buoys import distance_km
from .forecast import HOURLY_VARS, JSON, MODELS, Fetcher, http_get_json, parse_models
from .marine import MARINE_URL
from .models import Boat

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
KM_PER_NM = 1.852
SAMPLE_EVERY_H = 3
MAX_SAMPLES = 60
WATCH_HOURS = 4


@dataclass(frozen=True)
class Waypoint:
    name: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class Sample:
    """Where the boat is expected to be at one moment, and the forecast there and then."""

    time: datetime
    latitude: float
    longitude: float
    distance_nm: float
    leg: int
    wind_speed_kt: float | None = None
    wind_gust_kt: float | None = None
    wind_direction_deg: float | None = None
    wind_min_kt: float | None = None
    wind_max_kt: float | None = None
    precipitation_mm: float | None = None
    wave_height_m: float | None = None


@dataclass(frozen=True)
class Watch:
    start: datetime
    end: datetime
    wind_min_kt: float
    wind_max_kt: float
    gust_max_kt: float
    direction_label: str
    wave_max_m: float | None


def leg_nm(a: Waypoint, b: Waypoint) -> float:
    return distance_km(a.latitude, a.longitude, b.latitude, b.longitude) / KM_PER_NM


def interpolate(a: Waypoint, b: Waypoint, f: float) -> tuple[float, float]:
    """Point a fraction f along the great circle from a to b."""
    p1, l1, p2, l2 = map(math.radians, (a.latitude, a.longitude, b.latitude, b.longitude))
    d = 2 * math.asin(
        math.sqrt(
            math.sin((p2 - p1) / 2) ** 2
            + math.cos(p1) * math.cos(p2) * math.sin((l2 - l1) / 2) ** 2
        )
    )
    if d == 0:
        return a.latitude, a.longitude
    x1, x2 = math.sin((1 - f) * d) / math.sin(d), math.sin(f * d) / math.sin(d)
    x = x1 * math.cos(p1) * math.cos(l1) + x2 * math.cos(p2) * math.cos(l2)
    y = x1 * math.cos(p1) * math.sin(l1) + x2 * math.cos(p2) * math.sin(l2)
    z = x1 * math.sin(p1) + x2 * math.sin(p2)
    lat = math.degrees(math.atan2(z, math.hypot(x, y)))
    return round(lat, 3), round(math.degrees(math.atan2(y, x)), 3)


def plan_samples(route: list[Waypoint], departure: datetime, speed_kt: float) -> list[Sample]:
    """Positions every SAMPLE_EVERY_H hours of sailing, plus each waypoint, at hour resolution."""
    if len(route) < 2 or speed_kt <= 0:
        raise ValueError("A passage needs at least two waypoints and a positive boat speed")
    legs = [leg_nm(a, b) for a, b in zip(route, route[1:], strict=False)]
    total = sum(legs)
    hours = total / speed_kt
    step = max(SAMPLE_EVERY_H, math.ceil(hours / MAX_SAMPLES))
    at_waypoints = [sum(legs[:i]) / speed_kt for i in range(len(legs) + 1)]
    marks = sorted({*range(0, math.ceil(hours) + 1, step), *at_waypoints})
    samples = []
    for h in marks:
        h = min(h, hours)
        nm = h * speed_kt
        leg, before = _locate(legs, nm)
        a, b = route[leg], route[leg + 1]
        f = 0 if legs[leg] == 0 else min((nm - before) / legs[leg], 1)
        lat, lon = interpolate(a, b, f)
        t = (departure + timedelta(hours=h)).replace(minute=0, second=0, microsecond=0)
        if h % 1 >= 0.5:
            t += timedelta(hours=1)
        samples.append(Sample(t, lat, lon, round(nm, 1), leg))
    # One sample per hour; the later wins, so arrival at a waypoint is kept.
    return list({s.time: s for s in samples}.values())


def _locate(legs: list[float], nm: float) -> tuple[int, float]:
    before = 0.0
    for i, length in enumerate(legs):
        if nm <= before + length or i == len(legs) - 1:
            return i, before
        before += length
    return len(legs) - 1, before


def build_route_url(samples: list[Sample], timezone: str) -> str:
    """One Open-Meteo request for every sample position (it accepts lists of coordinates)."""
    first = min(s.time for s in samples).date()
    last = max(s.time for s in samples).date()
    params = {
        "latitude": ",".join(str(s.latitude) for s in samples),
        "longitude": ",".join(str(s.longitude) for s in samples),
        "hourly": ",".join(HOURLY_VARS),
        "models": ",".join(MODELS.values()),
        "wind_speed_unit": "kn",
        "timezone": timezone,
        "start_date": first.isoformat(),
        "end_date": last.isoformat(),
    }
    return f"{FORECAST_URL}?{urllib.parse.urlencode(params)}"


def build_route_marine_url(samples: list[Sample], timezone: str) -> str:
    first = min(s.time for s in samples).date()
    last = max(s.time for s in samples).date()
    params = {
        "latitude": ",".join(str(s.latitude) for s in samples),
        "longitude": ",".join(str(s.longitude) for s in samples),
        "hourly": "wave_height",
        "timezone": timezone,
        "start_date": first.isoformat(),
        "end_date": last.isoformat(),
    }
    return f"{MARINE_URL}?{urllib.parse.urlencode(params)}"


def _as_list(payload: JSON | list[JSON]) -> list[JSON]:
    # A single location comes back as one object, several as a list.
    return payload if isinstance(payload, list) else [payload]


def forecast_route(
    samples: list[Sample],
    timezone: str,
    fetch: Fetcher = http_get_json,
    *,
    with_waves: bool = True,
) -> list[Sample]:
    """Each sample filled in with the consensus forecast at its position and time."""
    payloads = _as_list(fetch(build_route_url(samples, timezone)))
    waves: list[JSON] = []
    if with_waves:
        try:
            waves = _as_list(fetch(build_route_marine_url(samples, timezone)))
        except (OSError, ValueError, KeyError):
            waves = []
    out = []
    for i, s in enumerate(samples):
        runs = parse_models(payloads[i]) if i < len(payloads) else {}
        hour = next((h for h in consensus(runs) if h.time == s.time), None)
        rng = next((r for r in spread(runs) if r.time == s.time), None)
        wave = None
        if i < len(waves):
            h = waves[i].get("hourly") or {}
            times = h.get("time") or []
            iso = s.time.strftime("%Y-%m-%dT%H:%M")
            if iso in times:
                wave = (h.get("wave_height") or [None] * len(times))[times.index(iso)]
        out.append(
            Sample(
                s.time,
                s.latitude,
                s.longitude,
                s.distance_nm,
                s.leg,
                wind_speed_kt=hour.wind_speed_kt if hour else None,
                wind_gust_kt=hour.wind_gust_kt if hour else None,
                wind_direction_deg=hour.wind_direction_deg if hour else None,
                wind_min_kt=rng.wind_min_kt if rng else None,
                wind_max_kt=rng.wind_max_kt if rng else None,
                precipitation_mm=hour.precipitation_mm if hour else None,
                wave_height_m=wave,
            )
        )
    return out


def watches(samples: list[Sample], hours: int = WATCH_HOURS) -> list[Watch]:
    """Conditions summarised per watch, aligned to the clock (00-04, 04-08, ...)."""
    groups: dict[datetime, list[Sample]] = {}
    for s in samples:
        if s.wind_speed_kt is None:
            continue
        start = s.time.replace(hour=s.time.hour - s.time.hour % hours)
        groups.setdefault(start, []).append(s)
    out = []
    for start, ss in sorted(groups.items()):
        winds = [s.wind_speed_kt for s in ss if s.wind_speed_kt is not None]
        gusts = [s.wind_gust_kt for s in ss if s.wind_gust_kt is not None]
        dirs = [s.wind_direction_deg for s in ss if s.wind_direction_deg is not None]
        wv = [s.wave_height_m for s in ss if s.wave_height_m is not None]
        out.append(
            Watch(
                start,
                start + timedelta(hours=hours),
                min(winds),
                max(winds),
                max(gusts) if gusts else max(winds),
                compass(circular_mean(dirs)),
                max(wv) if wv else None,
            )
        )
    return out


def when(t: datetime) -> str:
    """'Tue 2 am'."""
    return f"{t:%a} {t.hour % 12 or 12} {'am' if t.hour < 12 else 'pm'}"


def where(s: Sample) -> str:
    lat = f"{abs(s.latitude):.1f}{'N' if s.latitude >= 0 else 'S'}"
    lon = f"{abs(s.longitude):.1f}{'E' if s.longitude >= 0 else 'W'}"
    return f"near {lat} {lon} ({s.distance_nm:.0f} nm in)"


def passage_heads_ups(boat: Boat, samples: list[Sample]) -> list[str]:
    """Time and place anchored notes for the passage, in the forecaster voice."""
    known = [s for s in samples if s.wind_speed_kt is not None]
    notes = []
    if heavy := next((s for s in known if (s.wind_speed_kt or 0) >= boat.heavy_air_kt), None):
        notes.append(
            f"Around {when(heavy.time)}, {where(heavy)}, the breeze is forecast at "
            f"{heavy.wind_speed_kt:.0f}+ kt (gusts {heavy.wind_gust_kt:.0f}), so you might want "
            "to have your reefing and heavy-weather gear ready before then."
        )
    if light := next((s for s in known if (s.wind_speed_kt or 99) < 5), None):
        notes.append(
            f"Around {when(light.time)}, {where(light)}, the forecast drops to "
            f"{light.wind_speed_kt:.0f} kt, so progress could be slower than planned there."
        )
    if waves := next((s for s in known if (s.wave_height_m or 0) >= 2.5), None):
        notes.append(
            f"From {when(waves.time)}, {where(waves)}, waves are forecast at "
            f"{waves.wave_height_m:.1f} m."
        )
    if rain := next((s for s in known if (s.precipitation_mm or 0) >= 1), None):
        notes.append(
            f"Rain is forecast around {when(rain.time)}, {where(rain)}, so you might want "
            "wet-weather gear handy for that watch."
        )
    if missing := [s for s in samples if s.wind_speed_kt is None]:
        notes.append(
            f"There is no forecast yet from {when(missing[0].time)} onward; it is too far ahead."
        )
    return notes

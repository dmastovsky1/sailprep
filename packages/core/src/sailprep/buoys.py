"""Observed wind from NOAA National Data Buoy Center stations (buoys and coastal stations).

https://www.ndbc.noaa.gov/faq/measdes.shtml
"""

from __future__ import annotations

import math
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

STATIONS_URL = "https://www.ndbc.noaa.gov/activestations.xml"
REALTIME_URL = "https://www.ndbc.noaa.gov/data/realtime2/{station}.txt"

MS_TO_KT = 1.943844

TextFetcher = Callable[[str], str]


def http_get_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "sailprep/0.1"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        text: str = resp.read().decode("utf-8", "replace")
        return text


@dataclass(frozen=True)
class Station:
    id: str
    name: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class Reading:
    time: datetime  # UTC
    wind_speed_kt: float
    wind_gust_kt: float | None
    wind_direction_deg: float


def parse_stations(xml: str) -> list[Station]:
    """Active stations that report meteorological data (wind)."""
    return [
        Station(
            s.get("id", "").upper(),
            s.get("name", ""),
            float(s.get("lat", 0)),
            float(s.get("lon", 0)),
        )
        for s in ET.fromstring(xml).iter("station")
        if s.get("met") == "y"
    ]


def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def nearest_station(
    stations: list[Station], latitude: float, longitude: float, max_km: float = 25
) -> Station | None:
    """The closest wind-reporting station within max_km, or None."""
    best = min(
        stations,
        key=lambda s: distance_km(latitude, longitude, s.latitude, s.longitude),
        default=None,
    )
    if best and distance_km(latitude, longitude, best.latitude, best.longitude) <= max_km:
        return best
    return None


def parse_realtime(text: str) -> list[Reading]:
    """Readings from a realtime2 standard meteorological file, oldest first. MM means missing."""
    lines = [line.split() for line in text.splitlines() if line and not line.startswith("#")]
    header = text.splitlines()[0].lstrip("#").split() if text else []
    col = {name: i for i, name in enumerate(header)}
    out = []
    for f in lines:
        try:
            wdir, wspd = f[col["WDIR"]], f[col["WSPD"]]
            if "MM" in (wdir, wspd):
                continue
            gst = f[col["GST"]]
            y, mo, d, h, mi = (int(f[col[k]]) for k in ("YY", "MM", "DD", "hh", "mm"))
            t = datetime(y, mo, d, h, mi, tzinfo=UTC)
        except (KeyError, IndexError, ValueError):
            continue
        out.append(
            Reading(
                time=t,
                wind_speed_kt=round(float(wspd) * MS_TO_KT, 1),
                wind_gust_kt=None if gst == "MM" else round(float(gst) * MS_TO_KT, 1),
                wind_direction_deg=float(wdir),
            )
        )
    return sorted(out, key=lambda r: r.time)


def hourly(readings: list[Reading]) -> list[Reading]:
    """One reading per hour: whichever is closest to the hour, stamped on the hour."""
    best: dict[datetime, tuple[float, Reading]] = {}
    for r in readings:
        floor = r.time.replace(minute=0, second=0, microsecond=0)
        hour = floor if r.time.minute < 30 else floor + timedelta(hours=1)
        off = abs((r.time - hour).total_seconds())
        if hour not in best or off < best[hour][0]:
            best[hour] = (off, r)
    return [
        Reading(h, r.wind_speed_kt, r.wind_gust_kt, r.wind_direction_deg)
        for h, (_, r) in sorted(best.items())
    ]

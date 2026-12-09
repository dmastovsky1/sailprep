"""Recorded Newport forecast served when SAILPREP_DEMO_FORECAST=true.

For running the app with no network (screenshots, offline demos). Every place resolves to
Newport and every day repeats the same recorded day, and briefs say "Demo data".
"""

import json
import math
import urllib.parse
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent


# A semidiurnal tide: high water every 12 h 25 min from this moment.
TIDE_EPOCH = datetime(2026, 1, 1, 1, 30)
TIDE_PERIOD = timedelta(hours=12, minutes=25)


def demo_tides(first: date, last: date) -> dict[str, Any]:
    start, end = (
        datetime.combine(first, datetime.min.time()),
        datetime.combine(last, datetime.max.time()),
    )
    t = TIDE_EPOCH + TIDE_PERIOD * math.floor((start - TIDE_EPOCH) / TIDE_PERIOD)
    out = []
    while t <= end:
        for offset, height, kind in ((timedelta(0), "1.21", "H"), (TIDE_PERIOD / 2, "0.10", "L")):
            if start <= t + offset <= end:
                out.append({"t": f"{t + offset:%Y-%m-%d %H:%M}", "v": height, "type": kind})
        t += TIDE_PERIOD
    return {"predictions": out}


def demo_marine(first: date, days: int) -> dict[str, Any]:
    times = [f"{first + timedelta(days=d)}T{h:02d}:00" for d in range(days) for h in range(24)]
    waves = [round(0.4 + 0.5 * max(0.0, math.sin((h - 9) / 12 * math.pi)), 1) for h in range(24)]
    return {
        "hourly": {
            "time": times,
            "wave_height": waves * days,
            "wave_period": [4.5] * 24 * days,
            "wave_direction": [200] * 24 * days,
            "ocean_current_velocity": [1.5] * 24 * days,
            "ocean_current_direction": [30] * 24 * days,
        }
    }


def demo_fetch(url: str) -> Any:
    """One payload per location: several comma-separated coordinates give a list."""
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    locations = len(query.get("latitude", [""])[0].split(","))
    one = _demo_one(url)
    return [one] * locations if locations > 1 else one


def _demo_one(url: str) -> dict[str, Any]:
    if "geocoding" in url:
        data: dict[str, Any] = json.loads((HERE / "geocode.json").read_text())
        return data
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    if "mdapi" in url:
        return {"stations": [{"id": "8452660", "name": "Newport", "lat": 41.5043, "lng": -71.3261}]}
    if "datagetter" in url:
        first = datetime.strptime(query["begin_date"][0], "%Y%m%d").date()
        last = datetime.strptime(query["end_date"][0], "%Y%m%d").date()
        return demo_tides(first, last)
    first = date.fromisoformat(query["start_date"][0])
    last = date.fromisoformat(query["end_date"][0])
    if "marine-api" in url:
        return demo_marine(first, (last - first).days + 1)
    recorded = json.loads((HERE / "forecast.json").read_text())
    days = (last - first).days + 1
    hourly: dict[str, list[Any]] = {}
    for key, values in recorded["hourly"].items():
        if key == "time":
            hourly[key] = [
                f"{first + timedelta(days=d)}T{t[11:]}" for d in range(days) for t in values
            ]
        else:
            hourly[key] = values * days
    return {**recorded, "hourly": hourly}

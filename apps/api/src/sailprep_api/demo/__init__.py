"""Recorded Newport forecast served when SAILPREP_DEMO_FORECAST=true.

For running the app with no network (screenshots, offline demos). Every place resolves to
Newport and every day repeats the same recorded day, and briefs say "Demo data".
"""

import json
import urllib.parse
from datetime import date, timedelta
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent


def demo_fetch(url: str) -> dict[str, Any]:
    if "geocoding" in url:
        data: dict[str, Any] = json.loads((HERE / "geocode.json").read_text())
        return data
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    first = date.fromisoformat(query["start_date"][0])
    last = date.fromisoformat(query["end_date"][0])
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

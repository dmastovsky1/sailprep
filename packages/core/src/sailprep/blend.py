"""Combine several weather models into one consensus forecast and a measure of agreement."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from .analysis import angle_diff, circular_mean
from .models import HourlyForecast

Runs = Mapping[str, list[HourlyForecast]]


@dataclass(frozen=True)
class HourSpread:
    """How far apart the models are for one hour."""

    time: datetime
    models: int
    wind_min_kt: float
    wind_max_kt: float
    direction_range_deg: float


def _by_time(runs: Runs) -> dict[datetime, dict[str, HourlyForecast]]:
    table: dict[datetime, dict[str, HourlyForecast]] = {}
    for model, hours in runs.items():
        for h in hours:
            table.setdefault(h.time, {})[model] = h
    return dict(sorted(table.items()))


def _weighted_direction(dirs: list[float], weights: list[float]) -> float:
    s = sum(w * math.sin(math.radians(d)) for d, w in zip(dirs, weights, strict=True))
    c = sum(w * math.cos(math.radians(d)) for d, w in zip(dirs, weights, strict=True))
    return math.degrees(math.atan2(s, c)) % 360


def consensus(runs: Runs, weights: Mapping[str, float] | None = None) -> list[HourlyForecast]:
    """Weighted mean of the models for every hour any of them covers.

    Models without a weight count as 1. Direction is averaged on the circle, so 350 and 10
    degrees give north, not south.
    """
    out = []
    for time, hours in _by_time(runs).items():
        hs = list(hours.values())
        w = [max((weights or {}).get(m, 1.0), 1e-6) for m in hours]

        def mean(values: list[float], w: list[float] = w) -> float:
            return sum(v * wi for v, wi in zip(values, w, strict=True)) / sum(w)

        out.append(
            HourlyForecast(
                time=time,
                wind_speed_kt=round(mean([h.wind_speed_kt for h in hs]), 1),
                wind_gust_kt=round(mean([h.wind_gust_kt for h in hs]), 1),
                wind_direction_deg=round(
                    _weighted_direction([h.wind_direction_deg for h in hs], w)
                ),
                temperature_c=round(mean([h.temperature_c for h in hs]), 1),
                precipitation_mm=round(mean([h.precipitation_mm for h in hs]), 2),
            )
        )
    return out


def spread(runs: Runs) -> list[HourSpread]:
    """Per-hour range of wind speed and direction across the models."""
    out = []
    for time, hours in _by_time(runs).items():
        speeds = [h.wind_speed_kt for h in hours.values()]
        dirs = [h.wind_direction_deg for h in hours.values()]
        centre = circular_mean(dirs)
        offsets = [angle_diff(centre, d) for d in dirs]
        out.append(
            HourSpread(
                time=time,
                models=len(hours),
                wind_min_kt=min(speeds),
                wind_max_kt=max(speeds),
                direction_range_deg=round(max(offsets) - min(offsets)),
            )
        )
    return out

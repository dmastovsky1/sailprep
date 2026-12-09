"""Learn how a venue's forecasts tend to be wrong, from what sailors and buoys actually saw.

Errors are grouped by model, wind direction sector (8 x 45 degrees) and time of day, because
local effects (a sea breeze, a headland wind shadow) depend on both. Each group's correction is
a recency-weighted mean error (recent days count more than old ones), shrunk toward zero when
there are few samples, and only applied once the group has at least MIN_SAMPLES observations.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime

from .analysis import angle_diff
from .models import HourlyForecast

MIN_SAMPLES = 5
HALF_LIFE_DAYS = 30.0
# Pseudo-samples of "no error" added to every group, so a few odd days can't swing it far:
# a group with n samples keeps n / (n + SHRINK) of its mean error.
SHRINK = 2.0

Key = tuple[str, int, str]


@dataclass(frozen=True)
class Pair:
    """One observation and the forecast that was issued for the same hour and place."""

    model: str
    time: datetime
    forecast_speed_kt: float
    forecast_direction_deg: float
    observed_speed_kt: float
    observed_direction_deg: float
    age_days: float = 0.0


@dataclass(frozen=True)
class Correction:
    speed_kt: float
    direction_deg: float
    samples: int


def sector(direction_deg: float) -> int:
    """0 = N (337.5 to 22.5), 1 = NE, ... 7 = NW."""
    return int(((direction_deg % 360) + 22.5) // 45) % 8


def time_bucket(t: datetime) -> str:
    return "morning" if t.hour < 12 else "afternoon" if t.hour < 17 else "evening"


def key(model: str, t: datetime, direction_deg: float) -> Key:
    return (model, sector(direction_deg), time_bucket(t))


def fit(pairs: Iterable[Pair]) -> dict[Key, Correction]:
    groups: dict[Key, list[Pair]] = defaultdict(list)
    for p in pairs:
        groups[key(p.model, p.time, p.forecast_direction_deg)].append(p)

    table = {}
    for k, ps in groups.items():
        if len(ps) < MIN_SAMPLES:
            continue
        w = [0.5 ** (max(p.age_days, 0) / HALF_LIFE_DAYS) for p in ps]
        shrink = len(ps) / (len(ps) + SHRINK) / sum(w)
        speed = sum(
            wi * (p.observed_speed_kt - p.forecast_speed_kt) for wi, p in zip(w, ps, strict=True)
        )
        turn = sum(
            wi * angle_diff(p.forecast_direction_deg, p.observed_direction_deg)
            for wi, p in zip(w, ps, strict=True)
        )
        table[k] = Correction(round(speed * shrink, 1), round(turn * shrink), len(ps))
    return table


def apply(
    runs: Mapping[str, list[HourlyForecast]], table: Mapping[Key, Correction]
) -> dict[str, list[HourlyForecast]]:
    """Each model's forecast with its venue correction applied where one has been learned."""
    out = {}
    for model, hours in runs.items():
        corrected = []
        for h in hours:
            c = table.get(key(model, h.time, h.wind_direction_deg))
            if c is None:
                corrected.append(h)
                continue
            corrected.append(
                replace(
                    h,
                    wind_speed_kt=max(h.wind_speed_kt + c.speed_kt, 0.0),
                    wind_gust_kt=max(h.wind_gust_kt + c.speed_kt, 0.0),
                    wind_direction_deg=(h.wind_direction_deg + c.direction_deg) % 360,
                )
            )
        out[model] = corrected
    return out


def mean_abs_error(pairs: Iterable[Pair], table: Mapping[Key, Correction] | None = None) -> float:
    """Mean absolute wind speed error, raw or after applying a correction table."""
    errors = []
    for p in pairs:
        c = (table or {}).get(key(p.model, p.time, p.forecast_direction_deg))
        predicted = p.forecast_speed_kt + (c.speed_kt if c else 0.0)
        errors.append(abs(p.observed_speed_kt - predicted))
    return sum(errors) / len(errors) if errors else math.nan


# A model needs this many observations at a venue before its accuracy changes the blend.
MIN_PAIRS_FOR_WEIGHT = 10


@dataclass(frozen=True)
class ModelSkill:
    error_kt: float
    weight: float
    samples: int


def model_skill(pairs: Iterable[Pair]) -> dict[str, ModelSkill]:
    """How accurate each model has been at a venue, and the weight it earns in the blend.

    Weights are inverse squared (error + 1 kt), scaled so they average 1 across the rated
    models. Returns nothing unless at least two models have enough observations to compare.
    """
    by_model: dict[str, list[Pair]] = defaultdict(list)
    for p in pairs:
        by_model[p.model].append(p)
    errors = {}
    for model, ps in by_model.items():
        if len(ps) < MIN_PAIRS_FOR_WEIGHT:
            continue
        w = [0.5 ** (max(p.age_days, 0) / HALF_LIFE_DAYS) for p in ps]
        err = sum(
            wi * abs(p.observed_speed_kt - p.forecast_speed_kt) for wi, p in zip(w, ps, strict=True)
        )
        errors[model] = (err / sum(w), len(ps))
    if len(errors) < 2:
        return {}
    raw = {m: 1 / (e + 1) ** 2 for m, (e, _) in errors.items()}
    scale = len(raw) / sum(raw.values())
    return {
        m: ModelSkill(round(errors[m][0], 1), round(raw[m] * scale, 2), errors[m][1]) for m in raw
    }

"""Offshore passages: the forecast along a route, at the time the boat should be there."""

from datetime import datetime, timedelta
from typing import Annotated
from urllib.error import URLError

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sailprep.analysis import compass
from sailprep.boats import get_boat
from sailprep.forecast import Fetcher
from sailprep.offshore import (
    Waypoint,
    forecast_route,
    leg_nm,
    passage_heads_ups,
    plan_samples,
    watches,
)

from ..config import get_settings
from ..deps import get_fetcher
from ..schemas import BoatClassOut
from .boats import boat_out

router = APIRouter(prefix="/api/v1", tags=["offshore"])

# Global models run about 16 days ahead; beyond 10 days there is little skill to show.
MAX_PASSAGE = timedelta(days=10)


class WaypointIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class PassageIn(BaseModel):
    waypoints: list[WaypointIn] = Field(min_length=2, max_length=20)
    departure: datetime = Field(description="Local time at the start, no timezone")
    timezone: str = Field(default="UTC", max_length=64, description="IANA zone for all times")
    boat: str
    speed_kt: float = Field(gt=0, le=40, description="Expected average speed over the ground")


class SampleOut(BaseModel):
    time: datetime
    latitude: float
    longitude: float
    distance_nm: float
    leg: int
    wind_speed_kt: float | None
    wind_gust_kt: float | None
    wind_direction_deg: float | None
    direction_label: str | None
    wind_min_kt: float | None
    wind_max_kt: float | None
    wave_height_m: float | None


class WatchOut(BaseModel):
    start: datetime
    end: datetime
    wind_min_kt: float
    wind_max_kt: float
    gust_max_kt: float
    direction_label: str
    wave_max_m: float | None


class LegOut(BaseModel):
    start: str
    end: str
    distance_nm: float
    eta: datetime


class PassageOut(BaseModel):
    boat: BoatClassOut
    departure: datetime
    arrival: datetime
    timezone: str
    distance_nm: float
    legs: list[LegOut]
    samples: list[SampleOut]
    watches: list[WatchOut]
    heads_ups: list[str]
    provider: str


@router.post("/offshore", responses={404: {}, 422: {}, 502: {}})
def passage(plan: PassageIn, fetch: Annotated[Fetcher, Depends(get_fetcher)]) -> PassageOut:
    """Forecast along a passage: wind, gusts, waves and model spread at each expected position,
    summarised by 4-hour watch, with heads-ups. A forecast for the plan, not routing advice."""
    try:
        boat = get_boat(plan.boat)
    except ValueError as e:
        raise HTTPException(404, str(e)) from e
    route = [Waypoint(w.name, w.latitude, w.longitude) for w in plan.waypoints]
    lengths = [leg_nm(a, b) for a, b in zip(route, route[1:], strict=False)]
    duration = timedelta(hours=sum(lengths) / plan.speed_kt)
    if duration > MAX_PASSAGE:
        raise HTTPException(
            422, "Passages are limited to 10 days at your speed; forecasts lose skill beyond that"
        )
    departure = plan.departure.replace(tzinfo=None, second=0, microsecond=0)
    try:
        samples = forecast_route(
            plan_samples(route, departure, plan.speed_kt), plan.timezone, fetch
        )
    except (URLError, TimeoutError) as e:
        raise HTTPException(502, "The forecast provider is unavailable right now") from e
    except (KeyError, IndexError, ValueError) as e:
        raise HTTPException(502, "The forecast provider sent something unexpected") from e

    legs, run = [], 0.0
    for i, length in enumerate(lengths):
        run += length
        legs.append(
            LegOut(
                start=route[i].name,
                end=route[i + 1].name,
                distance_nm=round(length, 1),
                eta=departure + timedelta(hours=run / plan.speed_kt),
            )
        )
    return PassageOut(
        boat=boat_out(boat),
        departure=departure,
        arrival=departure + duration,
        timezone=plan.timezone,
        distance_nm=round(sum(lengths), 1),
        legs=legs,
        samples=[
            SampleOut(
                **{k: v for k, v in s.__dict__.items() if k != "precipitation_mm"},
                direction_label=compass(s.wind_direction_deg)
                if s.wind_direction_deg is not None
                else None,
            )
            for s in samples
        ],
        watches=[WatchOut(**w.__dict__) for w in watches(samples)],
        heads_ups=passage_heads_ups(boat, samples),
        provider="Demo data (recorded)" if get_settings().demo_forecast else "Open-Meteo",
    )

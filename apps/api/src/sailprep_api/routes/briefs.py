"""Race briefs for a venue, boat and race window, live or saved behind a short link."""

import secrets
from datetime import date, datetime, time
from typing import Annotated
from urllib.error import URLError

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sailprep.analysis import compass, summarize
from sailprep.blend import consensus, spread
from sailprep.boats import get_boat
from sailprep.forecast import MODEL_NAMES, Fetcher, geocode
from sailprep.models import Boat, RaceDay, Venue
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_session
from ..deps import get_fetcher
from ..forecasts import forecast_for, venue_row
from ..schemas import (
    BriefOut,
    BriefRequest,
    ConditionsOut,
    HourOut,
    ModelHourOut,
    ModelOut,
    SavedBriefOut,
    SourceOut,
    VenueOut,
)
from ..tables import SavedBrief
from ..tables import Venue as VenueRow
from .boats import boat_out

router = APIRouter(prefix="/api/v1", tags=["briefs"])

Fetch = Annotated[Fetcher, Depends(get_fetcher)]
DB = Annotated[Session, Depends(get_session)]


def check_plan(boat: str, start: time, end: time) -> Boat:
    if end <= start:
        raise HTTPException(422, "The race window must end after it starts")
    try:
        return get_boat(boat)
    except ValueError as e:
        raise HTTPException(404, str(e)) from e


def find_place(name: str, lat: float | None, lon: float | None, fetch: Fetcher) -> Venue:
    if lat is not None and lon is not None:
        return Venue(name, lat, lon)
    try:
        return geocode(name, fetch)
    except ValueError as e:
        raise HTTPException(404, str(e)) from e
    except (URLError, TimeoutError) as e:
        raise HTTPException(502, "Place search is unavailable right now") from e


def build_brief(
    session: Session,
    fetch: Fetcher,
    place: Venue,
    boat: Boat,
    day: date,
    start: time,
    end: time,
) -> BriefOut:
    try:
        forecast = forecast_for(session, place, day, day, fetch)
    except (URLError, TimeoutError) as e:
        raise HTTPException(502, "The forecast provider is unavailable right now") from e

    hours = consensus(forecast.runs)
    race = RaceDay(
        place, boat, datetime.combine(day, start), datetime.combine(day, end), hours=hours
    )
    try:
        c = summarize(race)
    except ValueError as e:
        raise HTTPException(404, "No forecast is available for that date yet") from e
    spreads = {s.time: s for s in spread(forecast.runs)}

    return BriefOut(
        venue=VenueOut(**place.__dict__),
        boat=boat_out(boat),
        date=day,
        start=start,
        end=end,
        discipline=race.discipline.value,
        conditions=ConditionsOut(
            wind_mean_kt=c.wind_mean_kt,
            wind_min_kt=c.wind_min_kt,
            wind_max_kt=c.wind_max_kt,
            gust_max_kt=c.gust_max_kt,
            gust_factor=c.gust_factor,
            direction_mean_deg=c.direction_mean_deg,
            direction_label=c.direction_label,
            direction_spread_deg=c.direction_spread_deg,
            temp_min_c=c.temp_min_c,
            temp_max_c=c.temp_max_c,
            precipitation_mm=c.precipitation_mm,
        ),
        heads_ups=c.notes,
        hours=[
            HourOut(
                time=h.time,
                in_race_window=race.start <= h.time <= race.end,
                wind_speed_kt=h.wind_speed_kt,
                wind_gust_kt=h.wind_gust_kt,
                wind_direction_deg=h.wind_direction_deg,
                direction_label=compass(h.wind_direction_deg),
                temperature_c=h.temperature_c,
                precipitation_mm=h.precipitation_mm,
                models=spreads[h.time].models,
                wind_min_kt=spreads[h.time].wind_min_kt,
                wind_max_kt=spreads[h.time].wind_max_kt,
            )
            for h in hours
        ],
        models=[
            ModelOut(
                key=key,
                name=MODEL_NAMES[key],
                hours=[
                    ModelHourOut(
                        time=h.time,
                        wind_speed_kt=h.wind_speed_kt,
                        wind_gust_kt=h.wind_gust_kt,
                        wind_direction_deg=h.wind_direction_deg,
                    )
                    for h in model_hours
                ],
            )
            for key, model_hours in forecast.runs.items()
        ],
        source=SourceOut(
            provider="Demo data (recorded)" if get_settings().demo_forecast else "Open-Meteo",
            models=[MODEL_NAMES[k] for k in forecast.runs],
            fetched_at=forecast.fetched_at,
        ),
    )


@router.get("/brief", responses={404: {}, 422: {}, 502: {}})
def get_brief(
    fetch: Fetch,
    session: DB,
    venue: Annotated[str, Query(min_length=2, max_length=100, description="Venue name")],
    boat: Annotated[str, Query(description="Boat class key, see /api/v1/boat-classes")],
    day: Annotated[date, Query(alias="date", description="Race day, YYYY-MM-DD")],
    start: Annotated[time, Query(description="First warning signal, HH:MM local")] = time(11),
    end: Annotated[time, Query(description="Last finish, HH:MM local")] = time(16),
    lat: Annotated[float | None, Query(ge=-90, le=90)] = None,
    lon: Annotated[float | None, Query(ge=-180, le=180)] = None,
) -> BriefOut:
    """Forecast brief for one race day. Give lat and lon to skip looking up the venue by name.

    The query string doubles as a share link that rebuilds the brief for whoever opens it.
    """
    boat_class = check_plan(boat, start, end)
    place = find_place(venue, lat, lon, fetch)
    return build_brief(session, fetch, place, boat_class, day, start, end)


@router.post("/briefs", status_code=status.HTTP_201_CREATED, responses={404: {}, 422: {}})
def save_brief(plan: BriefRequest, fetch: Fetch, session: DB) -> SavedBriefOut:
    """Save a race plan and get a short id for a link like /b/{id}."""
    check_plan(plan.boat, plan.start, plan.end)
    place = find_place(plan.venue, plan.lat, plan.lon, fetch)
    saved = SavedBrief(
        id=secrets.token_urlsafe(6),
        venue_id=venue_row(session, place).id,
        boat_key=plan.boat,
        race_date=plan.date,
        start_time=plan.start,
        end_time=plan.end,
    )
    session.add(saved)
    session.commit()
    return SavedBriefOut(id=saved.id)


@router.get("/briefs/{brief_id}", responses={404: {}, 502: {}})
def get_saved_brief(brief_id: str, fetch: Fetch, session: DB) -> BriefOut:
    """A saved brief, rebuilt from the latest forecast each time it is opened."""
    saved = session.get(SavedBrief, brief_id)
    if saved is None:
        raise HTTPException(404, "That brief link has expired or never existed")
    row = session.get_one(VenueRow, saved.venue_id)
    place = Venue(row.name, row.latitude, row.longitude, row.timezone)
    brief = build_brief(
        session,
        fetch,
        place,
        get_boat(saved.boat_key),
        saved.race_date,
        saved.start_time,
        saved.end_time,
    )
    brief.id = saved.id
    return brief

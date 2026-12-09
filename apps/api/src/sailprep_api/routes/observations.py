"""The end-of-day sailing log: what the wind actually did, to sharpen future forecasts."""

from datetime import UTC, datetime
from typing import Annotated
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_session
from ..sailors import CurrentSailor
from ..schemas import ObservationLogIn, ObservationOut
from ..tables import Observation, Venue
from .me import remember_venue

router = APIRouter(prefix="/api/v1", tags=["observations"])
DB = Annotated[Session, Depends(get_session)]


def zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


def observation_out(o: Observation, venue: str) -> ObservationOut:
    return ObservationOut(
        id=o.id,
        venue=venue,
        time=o.local_time,
        wind_speed_kt=o.wind_speed_kt,
        wind_gust_kt=o.wind_gust_kt,
        wind_direction_deg=o.wind_direction_deg,
        notes=o.notes,
        shared=o.shared,
    )


@router.post("/observations", status_code=status.HTTP_201_CREATED)
def log_day(log: ObservationLogIn, session: DB, sailor: CurrentSailor) -> list[ObservationOut]:
    """Log what you saw. Private unless shared: private logs only correct your own forecasts."""
    venue = remember_venue(session, sailor.id, log.venue)
    tz = zone(venue.timezone if venue.timezone != "auto" else log.venue.timezone)
    rows = []
    for r in log.readings:
        local = datetime.combine(log.date, r.time).replace(minute=0, second=0, microsecond=0)
        rows.append(
            Observation(
                venue_id=venue.id,
                sailor_id=sailor.id,
                observed_at=datetime.combine(log.date, r.time, tz).astimezone(UTC),
                local_time=local,
                wind_speed_kt=r.wind_speed_kt,
                wind_gust_kt=r.wind_gust_kt,
                wind_direction_deg=r.wind_direction_deg % 360,
                notes=log.notes,
                shared=log.shared,
            )
        )
    session.add_all(rows)
    session.commit()
    return [observation_out(o, venue.name) for o in rows]


@router.get("/me/observations")
def my_observations(session: DB, sailor: CurrentSailor) -> list[ObservationOut]:
    """Your logged readings, newest first (up to 200)."""
    rows = session.execute(
        select(Observation, Venue.name)
        .join(Venue, Venue.id == Observation.venue_id)
        .where(Observation.sailor_id == sailor.id)
        .order_by(Observation.local_time.desc())
        .limit(200)
    ).all()
    return [observation_out(o, name) for o, name in rows]


@router.delete(
    "/observations/{observation_id}", status_code=status.HTTP_204_NO_CONTENT, responses={404: {}}
)
def delete_observation(observation_id: int, session: DB, sailor: CurrentSailor) -> None:
    o = session.get(Observation, observation_id)
    if o is None or o.sailor_id != sailor.id:
        raise HTTPException(404, "No such observation in your log")
    session.delete(o)
    session.commit()

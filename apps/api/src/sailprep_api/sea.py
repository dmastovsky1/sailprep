"""Waves, currents and tide times for a brief. Best effort: a brief never fails for lack of them."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date
from urllib.error import URLError

from sailprep.forecast import Fetcher
from sailprep.marine import (
    TIDE_STATIONS_URL,
    SeaState,
    Tide,
    get_sea_state,
    get_tides,
    nearest_tide_station,
    parse_tide_stations,
)
from sailprep.models import Venue as Place
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .tables import Venue

log = logging.getLogger(__name__)
PROVIDER_ERRORS = (URLError, TimeoutError, KeyError, ValueError, TypeError)


@dataclass
class Sea:
    states: list[SeaState] = field(default_factory=list)
    tides: list[Tide] = field(default_factory=list)
    tide_station: str | None = None


def tide_station(session: Session, venue: Venue, fetch: Fetcher) -> str:
    """The venue's tide station id, looked up once and remembered ("" when there is none)."""
    if venue.tide_station is None:
        stations = parse_tide_stations(fetch(TIDE_STATIONS_URL))
        near = nearest_tide_station(stations, venue.latitude, venue.longitude)
        venue.tide_station = near.id if near else ""
        try:
            session.commit()
        except SQLAlchemyError:
            session.rollback()
    return venue.tide_station


def sea_for(session: Session, venue_id: int | None, place: Place, day: date, fetch: Fetcher) -> Sea:
    sea = Sea()
    try:
        sea.states = get_sea_state(place, day, day, fetch)
    except PROVIDER_ERRORS:
        log.warning("No sea state for %s", place.name, exc_info=True)
    if venue_id is None:
        return sea
    try:
        venue = session.get_one(Venue, venue_id)
        if station := tide_station(session, venue, fetch):
            sea.tides = get_tides(station, day, day, fetch)
            sea.tide_station = station
    except PROVIDER_ERRORS + (SQLAlchemyError,):
        session.rollback()
        log.warning("No tides for %s", place.name, exc_info=True)
    return sea

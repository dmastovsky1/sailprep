"""Scheduled jobs. `sailprep-worker refresh` pulls fresh forecasts for upcoming races and
the latest readings from nearby NOAA stations; `sailprep-worker loop` runs them on a timer
(the Docker Compose worker does this, hourly).
"""

from __future__ import annotations

import argparse
import logging
import time
from datetime import UTC, date, datetime, timedelta

from sailprep.buoys import (
    REALTIME_URL,
    STATIONS_URL,
    TextFetcher,
    hourly,
    http_get_text,
    nearest_station,
    parse_realtime,
    parse_stations,
)
from sailprep.forecast import Fetcher, http_get_json
from sailprep.models import Venue as Place
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, sessionmaker

from .config import get_settings
from .db import get_engine
from .deps import get_fetcher
from .forecasts import forecast_for
from .routes.observations import zone
from .tables import Observation, SavedBrief, Venue

log = logging.getLogger("sailprep.worker")

# Forecasts beyond about a week are too uncertain to be worth pulling for a race.
LOOKAHEAD_DAYS = 7


def refresh(session: Session, fetch: Fetcher = http_get_json, today: date | None = None) -> int:
    """Pull every model for each venue with a saved race in the next week. Returns pulls made."""
    today = today or date.today()
    last = today + timedelta(days=LOOKAHEAD_DAYS)
    venues = session.scalars(
        select(Venue)
        .join(SavedBrief, SavedBrief.venue_id == Venue.id)
        .where(SavedBrief.race_date.between(today, last))
        .distinct()
    ).all()
    for v in venues:
        place = Place(v.name, v.latitude, v.longitude, v.timezone)
        try:
            forecast_for(session, place, today, last, fetch, refresh=True)
        except OSError:
            log.exception("Could not refresh %s", v.name)
    return len(venues)


# realtime2 files hold 45 days; only recent hours are new on each run.
BUOY_HOURS = 48


def ingest_buoys(
    session: Session, fetch: TextFetcher = http_get_text, now: datetime | None = None
) -> int:
    """Store hourly wind from the NOAA station nearest each venue. Returns readings stored."""
    now = now or datetime.now(UTC)
    stations = None
    stored = 0
    for v in session.scalars(select(Venue)).all():
        if v.ndbc_station is None:
            stations = stations or parse_stations(fetch(STATIONS_URL))
            near = nearest_station(stations, v.latitude, v.longitude)
            v.ndbc_station = near.id if near else ""
            session.commit()
        if not v.ndbc_station:
            continue
        try:
            readings = hourly(parse_realtime(fetch(REALTIME_URL.format(station=v.ndbc_station))))
        except OSError:
            log.exception("Could not read station %s", v.ndbc_station)
            continue
        tz = zone(v.timezone)
        rows = [
            {
                "venue_id": v.id,
                "station": v.ndbc_station,
                "observed_at": r.time,
                "local_time": r.time.astimezone(tz).replace(tzinfo=None),
                "wind_speed_kt": r.wind_speed_kt,
                "wind_gust_kt": r.wind_gust_kt,
                "wind_direction_deg": r.wind_direction_deg,
                "shared": True,
            }
            for r in readings
            if r.time >= now - timedelta(hours=BUOY_HOURS)
        ]
        if rows:
            new = session.scalars(
                insert(Observation).values(rows).on_conflict_do_nothing().returning(Observation.id)
            ).all()
            stored += len(new)
        session.commit()
    return stored


def run_jobs() -> None:
    with sessionmaker(bind=get_engine())() as session:
        log.info("Refreshed forecasts for %d venues", refresh(session, get_fetcher()))
        if not get_settings().demo_forecast:
            log.info("Stored %d station readings", ingest_buoys(session))


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    parser = argparse.ArgumentParser(prog="sailprep-worker")
    sub = parser.add_subparsers(dest="job", required=True)
    sub.add_parser("refresh", help="pull forecasts and station readings once")
    loop = sub.add_parser("loop", help="run every job, then sleep, forever")
    loop.add_argument("--every", type=int, default=3600, help="seconds between runs")
    args = parser.parse_args(argv)

    if args.job == "refresh":
        run_jobs()
        return
    while True:
        try:
            run_jobs()
        except Exception:
            log.exception("Job run failed; retrying next cycle")
        time.sleep(args.every)


if __name__ == "__main__":
    main()

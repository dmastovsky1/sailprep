"""Scheduled jobs. `sailprep-worker refresh` pulls fresh forecasts for upcoming races;
`sailprep-worker loop` runs every job on a timer (the Docker Compose worker does this).
"""

from __future__ import annotations

import argparse
import logging
import time
from datetime import date, timedelta

from sailprep.forecast import Fetcher, http_get_json
from sailprep.models import Venue as Place
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from .db import get_engine
from .deps import get_fetcher
from .forecasts import forecast_for
from .tables import SavedBrief, Venue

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


def run_jobs() -> None:
    with sessionmaker(bind=get_engine())() as session:
        log.info("Refreshed forecasts for %d venues", refresh(session, get_fetcher()))


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    parser = argparse.ArgumentParser(prog="sailprep-worker")
    sub = parser.add_subparsers(dest="job", required=True)
    sub.add_parser("refresh", help="pull forecasts for upcoming races once")
    loop = sub.add_parser("loop", help="run every job, then sleep, forever")
    loop.add_argument("--every", type=int, default=3 * 3600, help="seconds between runs")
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

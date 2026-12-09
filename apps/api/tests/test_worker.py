from datetime import date, time

from alembic import command
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from sailprep_api.config import get_settings
from sailprep_api.migrate import alembic_config
from sailprep_api.tables import ForecastRun, SavedBrief, Venue
from sailprep_api.worker import refresh

from .conftest import FakeFetch


def add_race(db: Session, day: date) -> None:
    venue = Venue(name="Newport", latitude=41.49, longitude=-71.33, timezone="America/New_York")
    db.add(venue)
    db.flush()
    db.add(
        SavedBrief(
            id=f"r{day:%m%d}",
            venue_id=venue.id,
            boat_key="j70",
            race_date=day,
            start_time=time(11),
            end_time=time(16),
        )
    )
    db.commit()


def test_refresh_pulls_venues_with_races_this_week(db: Session, fake_fetch: FakeFetch) -> None:
    add_race(db, date(2026, 7, 18))
    assert refresh(db, fake_fetch, today=date(2026, 7, 15)) == 1
    assert "start_date=2026-07-15" in fake_fetch.calls[0]
    assert "end_date=2026-07-22" in fake_fetch.calls[0]
    assert len(db.scalars(select(ForecastRun)).all()) == 4


def test_refresh_skips_past_and_distant_races(db: Session, fake_fetch: FakeFetch) -> None:
    add_race(db, date(2026, 7, 1))
    assert refresh(db, fake_fetch, today=date(2026, 7, 15)) == 0
    assert fake_fetch.calls == []


def test_migrations_match_the_tables(test_engine: Engine) -> None:
    # Fails if tables.py changed without a matching migration.
    command.check(alembic_config(get_settings().database_url))

"""Forecasts per model, stored on every fetch and reused while fresh."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from sailprep.forecast import MODELS, Fetcher, build_models_url, parse_models
from sailprep.models import HourlyForecast
from sailprep.models import Venue as Place
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .tables import ForecastPoint, ForecastRun, Venue

# Models update every 1 to 6 hours, so a stored pull is reused for this long.
FRESH_FOR = timedelta(hours=3)


@dataclass
class ModelForecast:
    runs: dict[str, list[HourlyForecast]]
    fetched_at: datetime
    # The stored venue, or None when the database is unavailable.
    venue_id: int | None = None


def venue_row(session: Session, place: Place) -> Venue:
    """The stored venue at this position (to about 100 m), created on first use."""
    lat, lon = round(place.latitude, 3), round(place.longitude, 3)
    session.execute(
        insert(Venue)
        .values(name=place.name, latitude=lat, longitude=lon, timezone=place.timezone)
        .on_conflict_do_nothing()
    )
    row = session.scalars(select(Venue).where(Venue.latitude == lat, Venue.longitude == lon)).one()
    return row


def _stored(session: Session, venue_id: int, first: date, last: date) -> ModelForecast | None:
    since = datetime.now(UTC) - FRESH_FOR
    runs = session.scalars(
        select(ForecastRun)
        .where(
            ForecastRun.venue_id == venue_id,
            ForecastRun.fetched_at >= since,
            ForecastRun.first_day <= first,
            ForecastRun.last_day >= last,
        )
        .order_by(ForecastRun.fetched_at.desc())
    ).all()
    if not runs:
        return None
    # Only the latest pull: every model in it shares one fetched_at.
    latest = [r for r in runs if r.fetched_at == runs[0].fetched_at]
    points = session.scalars(
        select(ForecastPoint)
        .where(ForecastPoint.run_id.in_([r.id for r in latest]))
        .order_by(ForecastPoint.time)
    ).all()
    model_of = {r.id: r.model for r in latest}
    out: dict[str, list[HourlyForecast]] = defaultdict(list)
    for p in points:
        if first <= p.time.date() <= last:
            out[model_of[p.run_id]].append(
                HourlyForecast(
                    p.time,
                    p.wind_speed_kt,
                    p.wind_gust_kt,
                    p.wind_direction_deg,
                    p.temperature_c,
                    p.precipitation_mm,
                )
            )
    ordered = {m: out[m] for m in MODELS if m in out}
    return ModelForecast(ordered, runs[0].fetched_at, venue_id)


def store(
    session: Session, venue_id: int, first: date, last: date, forecast: ModelForecast
) -> None:
    for model, hours in forecast.runs.items():
        run = ForecastRun(
            venue_id=venue_id,
            model=model,
            fetched_at=forecast.fetched_at,
            first_day=first,
            last_day=last,
        )
        session.add(run)
        session.flush()
        session.add_all(
            ForecastPoint(
                run_id=run.id,
                time=h.time,
                wind_speed_kt=h.wind_speed_kt,
                wind_gust_kt=h.wind_gust_kt,
                wind_direction_deg=h.wind_direction_deg,
                temperature_c=h.temperature_c,
                precipitation_mm=h.precipitation_mm,
            )
            for h in hours
        )


def forecast_for(
    session: Session,
    place: Place,
    first: date,
    last: date,
    fetch: Fetcher,
    *,
    refresh: bool = False,
) -> ModelForecast:
    """Every model's forecast for these days: from the database if fresh, else fetched and stored.

    The database is a cache and an archive, not a dependency: if it is down, the forecast is
    fetched live and the brief still works.
    """
    try:
        venue = venue_row(session, place)
        venue_id: int | None = venue.id
        if not refresh and (hit := _stored(session, venue.id, first, last)):
            return hit
    except SQLAlchemyError:
        session.rollback()
        venue_id = None

    payload = fetch(build_models_url(place, first, last))
    fresh = ModelForecast(parse_models(payload), datetime.now(UTC), venue_id)
    if venue_id is not None and fresh.runs:
        try:
            # Venues given as coordinates start with timezone "auto"; learn the real one.
            if venue.timezone == "auto" and payload.get("timezone"):
                venue.timezone = payload["timezone"]
            store(session, venue_id, first, last, fresh)
            session.commit()
        except SQLAlchemyError:
            session.rollback()
            fresh.venue_id = None
    return fresh

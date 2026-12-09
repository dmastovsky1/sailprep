"""Database tables. Change these, then add an Alembic migration (see migrations/)."""

from datetime import date, datetime, time

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Time,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Venue(Base):
    """A place people race. One row per position, however many briefs use it."""

    __tablename__ = "venues"
    __table_args__ = (UniqueConstraint("latitude", "longitude"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    latitude: Mapped[float]
    longitude: Mapped[float]
    timezone: Mapped[str] = mapped_column(String(64))
    # Nearest NOAA buoy or coastal station; "" once looked up and none is close enough.
    ndbc_station: Mapped[str | None] = mapped_column(String(16))
    # Nearest NOAA tide prediction station, "" when none is close (outside the US, lakes).
    tide_station: Mapped[str | None] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SavedBrief(Base):
    """A race plan saved so it has a short link. Anyone with the id can open it."""

    __tablename__ = "saved_briefs"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    venue_id: Mapped[int] = mapped_column(ForeignKey("venues.id"), index=True)
    boat_key: Mapped[str] = mapped_column(String(32))
    race_date: Mapped[date] = mapped_column(Date, index=True)
    start_time: Mapped[time] = mapped_column(Time)
    end_time: Mapped[time] = mapped_column(Time)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ForecastRun(Base):
    """One pull of one model for one venue. Kept forever so accuracy can be measured later."""

    __tablename__ = "forecast_runs"
    __table_args__ = (Index("ix_forecast_runs_venue_fetched", "venue_id", "fetched_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    venue_id: Mapped[int] = mapped_column(ForeignKey("venues.id"))
    model: Mapped[str] = mapped_column(String(16))
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    first_day: Mapped[date] = mapped_column(Date)
    last_day: Mapped[date] = mapped_column(Date)


class ForecastPoint(Base):
    """One hour of one run, in the venue's local time."""

    __tablename__ = "forecast_points"

    run_id: Mapped[int] = mapped_column(
        ForeignKey("forecast_runs.id", ondelete="CASCADE"), primary_key=True
    )
    time: Mapped[datetime] = mapped_column(DateTime, primary_key=True)
    wind_speed_kt: Mapped[float]
    wind_gust_kt: Mapped[float]
    wind_direction_deg: Mapped[float]
    temperature_c: Mapped[float]
    precipitation_mm: Mapped[float]


class Sailor(Base):
    """Someone using the app without an account, known by a random key kept in their browser.

    Only a hash of the key is stored, so a database leak can't be used to act as them.
    """

    __tablename__ = "sailors"

    id: Mapped[int] = mapped_column(primary_key=True)
    key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    boat_key: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SailorVenue(Base):
    __tablename__ = "sailor_venues"

    sailor_id: Mapped[int] = mapped_column(
        ForeignKey("sailors.id", ondelete="CASCADE"), primary_key=True
    )
    venue_id: Mapped[int] = mapped_column(ForeignKey("venues.id"), primary_key=True)
    last_used_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Observation(Base):
    """Wind actually seen at a venue, logged by a sailor or read from a station.

    Sailor logs are private unless shared. Private logs only correct that sailor's forecasts;
    shared logs and station readings correct everyone's.
    """

    __tablename__ = "observations"
    __table_args__ = (
        Index("ix_observations_venue_time", "venue_id", "local_time"),
        UniqueConstraint("venue_id", "station", "observed_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    venue_id: Mapped[int] = mapped_column(ForeignKey("venues.id"))
    sailor_id: Mapped[int | None] = mapped_column(ForeignKey("sailors.id", ondelete="CASCADE"))
    station: Mapped[str | None] = mapped_column(String(16))
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # The venue-local hour, matching forecast_points.time.
    local_time: Mapped[datetime] = mapped_column(DateTime)
    wind_speed_kt: Mapped[float]
    wind_gust_kt: Mapped[float | None]
    wind_direction_deg: Mapped[float]
    notes: Mapped[str | None] = mapped_column(String(1000))
    shared: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class VenueNote(Base):
    """Local knowledge about a venue, written by a sailor. Private unless shared."""

    __tablename__ = "venue_notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    venue_id: Mapped[int] = mapped_column(ForeignKey("venues.id"), index=True)
    sailor_id: Mapped[int] = mapped_column(ForeignKey("sailors.id", ondelete="CASCADE"))
    body: Mapped[str] = mapped_column(String(2000))
    shared: Mapped[bool] = mapped_column(Boolean, default=False)
    # Shown with shared notes; None means anonymous.
    author_name: Mapped[str | None] = mapped_column(String(60))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

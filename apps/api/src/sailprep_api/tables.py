"""Database tables. Change these, then add an Alembic migration (see migrations/)."""

from datetime import date, datetime, time

from sqlalchemy import (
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

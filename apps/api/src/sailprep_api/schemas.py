"""Response models: the API's public contract, independent of core internals."""

from datetime import date, datetime, time

from pydantic import BaseModel, Field


class VenueOut(BaseModel):
    name: str
    latitude: float
    longitude: float
    timezone: str


class BoatClassOut(BaseModel):
    key: str
    name: str
    type: str
    crew: int
    min_wind_kt: float
    max_wind_kt: float
    heavy_air_kt: float
    foiling_kt: float | None


class ConditionsOut(BaseModel):
    wind_mean_kt: float
    wind_min_kt: float
    wind_max_kt: float
    gust_max_kt: float
    gust_factor: float
    direction_mean_deg: float
    direction_label: str
    direction_spread_deg: float
    temp_min_c: float
    temp_max_c: float
    precipitation_mm: float


class HourOut(BaseModel):
    time: datetime
    in_race_window: bool
    wind_speed_kt: float
    wind_gust_kt: float
    wind_direction_deg: float
    direction_label: str
    temperature_c: float
    precipitation_mm: float
    # Range across the weather models for this hour: a wide range means low confidence.
    models: int
    wind_min_kt: float
    wind_max_kt: float


class ModelHourOut(BaseModel):
    time: datetime
    wind_speed_kt: float
    wind_gust_kt: float
    wind_direction_deg: float


class ModelOut(BaseModel):
    key: str
    name: str
    hours: list[ModelHourOut]


class SourceOut(BaseModel):
    provider: str
    models: list[str]
    fetched_at: datetime


class BriefOut(BaseModel):
    venue: VenueOut
    boat: BoatClassOut
    date: date
    start: time
    end: time
    discipline: str
    conditions: ConditionsOut
    heads_ups: list[str]
    hours: list[HourOut]
    models: list[ModelOut]
    source: SourceOut
    # Set when the brief was saved and has a short link.
    id: str | None = None


class BriefRequest(BaseModel):
    venue: str = Field(min_length=2, max_length=100)
    boat: str
    date: date
    start: time = time(11)
    end: time = time(16)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)


class SavedBriefOut(BaseModel):
    id: str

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
    # Before the venue correction; equal to the values above when none applies.
    raw_wind_speed_kt: float
    raw_wind_direction_deg: float


class CorrectionOut(BaseModel):
    """What the learned venue correction changed during the race window."""

    observations: int
    speed_kt: float
    direction_deg: float


class ModelHourOut(BaseModel):
    time: datetime
    wind_speed_kt: float
    wind_gust_kt: float
    wind_direction_deg: float


class ModelOut(BaseModel):
    key: str
    name: str
    hours: list[ModelHourOut]
    # Set once the model has enough observations at this venue to be rated.
    error_kt: float | None = None
    weight: float = 1.0


class SeaHourOut(BaseModel):
    time: datetime
    wave_height_m: float | None
    wave_period_s: float | None
    wave_direction_deg: float | None
    current_kt: float | None
    current_direction_deg: float | None


class TideOut(BaseModel):
    time: datetime
    height_m: float
    high: bool


class NoteOut(BaseModel):
    id: int
    venue: str
    body: str
    shared: bool
    # The author's chosen name on shared notes; None when anonymous or private.
    author: str | None
    mine: bool
    created_at: datetime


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
    correction: CorrectionOut | None = None
    sea: list[SeaHourOut] = []
    tides: list[TideOut] = []
    tide_station: str | None = None
    notes: list[NoteOut] = []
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


class VenueIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    timezone: str = Field(default="auto", max_length=64)


class MeOut(BaseModel):
    boat: str | None
    venues: list[VenueOut]


class BoatChoice(BaseModel):
    boat: str


class ReadingIn(BaseModel):
    time: time
    wind_speed_kt: float = Field(ge=0, le=100)
    wind_gust_kt: float | None = Field(default=None, ge=0, le=120)
    wind_direction_deg: float = Field(ge=0, le=360)


class ObservationLogIn(BaseModel):
    """What a sailor saw on the water: a few readings through the day."""

    venue: VenueIn
    date: date
    readings: list[ReadingIn] = Field(min_length=1, max_length=24)
    notes: str | None = Field(default=None, max_length=1000)
    shared: bool = False


class ObservationOut(BaseModel):
    id: int
    venue: str
    time: datetime
    wind_speed_kt: float
    wind_gust_kt: float | None
    wind_direction_deg: float
    notes: str | None
    shared: bool

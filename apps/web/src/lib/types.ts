// Mirrors the API's response models in apps/api/src/sailprep_api/schemas.py.

export interface Venue {
  name: string;
  latitude: number;
  longitude: number;
  timezone: string;
}

export type BoatType = "dinghy" | "foiler" | "keelboat";

export interface BoatClass {
  key: string;
  name: string;
  type: BoatType;
  crew: number;
  min_wind_kt: number;
  max_wind_kt: number;
  heavy_air_kt: number;
  foiling_kt: number | null;
}

export interface Conditions {
  wind_mean_kt: number;
  wind_min_kt: number;
  wind_max_kt: number;
  gust_max_kt: number;
  gust_factor: number;
  direction_mean_deg: number;
  direction_label: string;
  direction_spread_deg: number;
  temp_min_c: number;
  temp_max_c: number;
  precipitation_mm: number;
}

export interface Hour {
  time: string;
  in_race_window: boolean;
  wind_speed_kt: number;
  wind_gust_kt: number;
  wind_direction_deg: number;
  direction_label: string;
  temperature_c: number;
  precipitation_mm: number;
  /** Range across the weather models this hour; a wide range means low confidence. */
  models: number;
  wind_min_kt: number;
  wind_max_kt: number;
  /** Before the venue correction; equal to the values above when none applies. */
  raw_wind_speed_kt: number;
  raw_wind_direction_deg: number;
}

/** What the learned venue correction changed, on average, in the race window. */
export interface Correction {
  observations: number;
  speed_kt: number;
  direction_deg: number;
}

export interface ModelHour {
  time: string;
  wind_speed_kt: number;
  wind_gust_kt: number;
  wind_direction_deg: number;
}

export interface ModelRun {
  key: string;
  name: string;
  hours: ModelHour[];
  /** Average wind speed error at this venue, once the model has enough observations. */
  error_kt: number | null;
  /** Weight in the consensus: 1 is neutral, higher means more accurate here. */
  weight: number;
}

export interface SeaHour {
  time: string;
  wave_height_m: number | null;
  wave_period_s: number | null;
  wave_direction_deg: number | null;
  current_kt: number | null;
  current_direction_deg: number | null;
}

export interface Tide {
  time: string;
  height_m: number;
  high: boolean;
}

export interface Note {
  id: number;
  venue: string;
  body: string;
  shared: boolean;
  author: string | null;
  mine: boolean;
  created_at: string;
}

export interface Brief {
  venue: Venue;
  boat: BoatClass;
  date: string;
  start: string;
  end: string;
  discipline: string;
  conditions: Conditions;
  heads_ups: string[];
  hours: Hour[];
  models: ModelRun[];
  correction: Correction | null;
  sea: SeaHour[];
  tides: Tide[];
  tide_station: string | null;
  notes: Note[];
  source: { provider: string; models: string[]; fetched_at: string };
  /** Set when the brief was saved and has a short link. */
  id: string | null;
}

export interface BriefQuery {
  venue: string;
  boat: string;
  date: string;
  start: string;
  end: string;
  lat?: string;
  lon?: string;
}

export interface Me {
  boat: string | null;
  venues: Venue[];
}

export interface Reading {
  time: string;
  wind_speed_kt: number;
  wind_gust_kt: number | null;
  wind_direction_deg: number;
}

export interface Observation extends Reading {
  id: number;
  venue: string;
  notes: string | null;
  shared: boolean;
}

export interface Waypoint {
  name: string;
  latitude: number;
  longitude: number;
}

export interface PassageSample {
  time: string;
  latitude: number;
  longitude: number;
  distance_nm: number;
  leg: number;
  wind_speed_kt: number | null;
  wind_gust_kt: number | null;
  wind_direction_deg: number | null;
  direction_label: string | null;
  wind_min_kt: number | null;
  wind_max_kt: number | null;
  wave_height_m: number | null;
}

export interface Watch {
  start: string;
  end: string;
  wind_min_kt: number;
  wind_max_kt: number;
  gust_max_kt: number;
  direction_label: string;
  wave_max_m: number | null;
}

export interface Passage {
  boat: BoatClass;
  departure: string;
  arrival: string;
  timezone: string;
  distance_nm: number;
  legs: { start: string; end: string; distance_nm: number; eta: string }[];
  samples: PassageSample[];
  watches: Watch[];
  heads_ups: string[];
  provider: string;
}

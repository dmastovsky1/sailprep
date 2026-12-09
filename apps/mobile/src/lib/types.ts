// The subset of the API's response models the phone app uses (see apps/web/src/lib/types.ts).

export interface Venue {
  name: string;
  latitude: number;
  longitude: number;
  timezone: string;
}

export interface BoatClass {
  key: string;
  name: string;
  type: "dinghy" | "foiler" | "keelboat";
}

export interface Hour {
  time: string;
  in_race_window: boolean;
  wind_speed_kt: number;
  wind_gust_kt: number;
  wind_direction_deg: number;
  direction_label: string;
  wind_min_kt: number;
  wind_max_kt: number;
}

export interface Brief {
  venue: Venue;
  boat: BoatClass;
  date: string;
  start: string;
  end: string;
  conditions: {
    wind_mean_kt: number;
    wind_min_kt: number;
    wind_max_kt: number;
    gust_max_kt: number;
    direction_label: string;
    direction_mean_deg: number;
  };
  heads_ups: string[];
  hours: Hour[];
  source: { provider: string; fetched_at: string };
}

/** What the phone needs to rebuild a brief: pinned to coordinates so it never re-geocodes. */
export interface Plan {
  venue: string;
  lat: number;
  lon: number;
  boat: string;
  date: string;
  start: string;
  end: string;
}

/** A brief kept on the phone so it opens with no signal, out on the water. */
export interface SavedBrief {
  plan: Plan;
  brief: Brief;
  savedAt: string;
  /** Set when a refresh found the forecast moved enough to mention. */
  change: string | null;
}

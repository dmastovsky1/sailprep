import type { Brief } from "./types";

export function brief(over: Partial<Brief["conditions"]> = {}, date = "2026-12-12"): Brief {
  return {
    venue: { name: "Newport", latitude: 41.49, longitude: -71.31, timezone: "America/New_York" },
    boat: { key: "j70", name: "J/70", type: "keelboat" },
    date,
    start: "11:00:00",
    end: "15:00:00",
    conditions: {
      wind_mean_kt: 12,
      wind_min_kt: 10,
      wind_max_kt: 14,
      gust_max_kt: 18,
      direction_label: "SW",
      direction_mean_deg: 225,
      ...over,
    },
    heads_ups: [],
    hours: [],
    source: { provider: "Open-Meteo", fetched_at: "2026-12-09T10:00:00Z" },
  };
}

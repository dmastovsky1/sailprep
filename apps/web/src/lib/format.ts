import type { Brief, BriefQuery, Hour, ModelRun } from "./types";

const BRIEF_KEYS = ["venue", "boat", "date", "start", "end", "lat", "lon"] as const;

/** Query string shared by the brief page URL and the API call, so a link is the brief. */
export function briefSearch(q: BriefQuery): string {
  const params = new URLSearchParams();
  for (const key of BRIEF_KEYS) {
    const value = q[key];
    if (value) params.set(key, value);
  }
  return params.toString();
}

/** The plan behind a brief, pinned to its coordinates so it never needs looking up again. */
export function planOf(brief: Brief): BriefQuery {
  return {
    venue: brief.venue.name,
    boat: brief.boat.key,
    date: brief.date,
    start: brief.start.slice(0, 5),
    end: brief.end.slice(0, 5),
    lat: String(brief.venue.latitude),
    lon: String(brief.venue.longitude),
  };
}

/** Read a brief query from page search params; null if anything required is missing. */
export function parseBriefQuery(
  sp: Record<string, string | string[] | undefined>,
): BriefQuery | null {
  const get = (k: string) => {
    const v = sp[k];
    return Array.isArray(v) ? v[0] : v;
  };
  const venue = get("venue");
  const boat = get("boat");
  const date = get("date");
  if (!venue || !boat || !date || !/^\d{4}-\d{2}-\d{2}$/.test(date)) return null;
  return {
    venue,
    boat,
    date,
    start: get("start") ?? "11:00",
    end: get("end") ?? "16:00",
    lat: get("lat"),
    lon: get("lon"),
  };
}

/** "2026-07-18T14:00:00" -> "2 pm". Times are already venue-local from the API. */
export function hourLabel(iso: string): string {
  const h = Number(iso.slice(11, 13));
  if (h === 0) return "12 am";
  if (h === 12) return "noon";
  return h < 12 ? `${h} am` : `${h - 12} pm`;
}

/** "14:00:00" or "14:00" -> "2 pm"; keeps minutes when they matter ("2:30 pm"). */
export function clockLabel(t: string): string {
  const [h, m] = t.split(":").map(Number);
  const base = hourLabel(`0000-00-00T${String(h).padStart(2, "0")}`);
  if (!m) return base;
  const [num, suffix] = base === "noon" ? ["12", "pm"] : base.split(" ");
  return `${num}:${String(m).padStart(2, "0")} ${suffix}`;
}

const WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

/** "2026-07-18" -> "Saturday 18 July 2026", identical on server and browser in any timezone. */
export function longDate(d: string): string {
  const [y, m, day] = d.split("-").map(Number);
  const weekday = WEEKDAYS[new Date(Date.UTC(y, m - 1, day)).getUTCDay()];
  return `${weekday} ${day} ${MONTHS[m - 1]} ${y}`;
}

export const round = (n: number) => Math.round(n);

/**
 * How closely the weather models agree on wind speed during the race window.
 * Spreads up to 3 kt are normal; beyond 6 kt the forecast is genuinely uncertain.
 */
export function agreement(hours: Hour[]): { label: string; detail: string } {
  const window = hours.filter((h) => h.in_race_window);
  if (!window.length || Math.max(...window.map((h) => h.models)) < 2) {
    return { label: "One model", detail: "no second model to compare" };
  }
  const widest = Math.max(...window.map((h) => h.wind_max_kt - h.wind_min_kt));
  const detail = `models within ${Math.round(widest)} kt`;
  if (widest <= 3) return { label: "Models agree", detail };
  if (widest <= 6) return { label: "Some disagreement", detail };
  return { label: "Models disagree", detail };
}

/** "+2.1 kt and 4° right" / "1 kt lighter" style summary of a venue correction. */
export function correctionLabel(speedKt: number, directionDeg: number): string {
  const parts = [];
  if (Math.abs(speedKt) >= 0.5) {
    parts.push(`${Math.abs(speedKt).toFixed(1)} kt ${speedKt > 0 ? "more" : "less"} wind`);
  }
  if (Math.abs(directionDeg) >= 3) {
    parts.push(`${Math.abs(Math.round(directionDeg))}° ${directionDeg > 0 ? "right" : "left"}`);
  }
  return parts.length ? parts.join(" and ") : "a small adjustment";
}

/** "1:42 pm" from a local ISO time; minutes only when not on the hour. */
export function timeLabel(iso: string): string {
  const h = Number(iso.slice(11, 13));
  const m = iso.slice(14, 16);
  return `${h % 12 || 12}${m === "00" ? "" : `:${m}`} ${h < 12 ? "am" : "pm"}`;
}

/** Which models the blend leans on, once accuracy at this venue is known; null before that. */
export function blendLabel(models: ModelRun[]): string | null {
  const rated = models.filter((m) => m.error_kt !== null).sort((a, b) => b.weight - a.weight);
  if (rated.length < 2) return null;
  const list = rated.map((m) => `${m.name} ±${m.error_kt!.toFixed(1)} kt`).join(", ");
  return `Blend weighted toward ${rated[0].name}, the most accurate model here (average error: ${list}).`;
}

const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

/** "Fri 1 pm" from a local ISO time, for multi-day passages. */
export function dayHourLabel(iso: string): string {
  const [y, m, d] = iso.slice(0, 10).split("-").map(Number);
  const day = DAYS[new Date(Date.UTC(y, m - 1, d)).getUTCDay()];
  return `${day} ${hourLabel(iso)}`;
}

/** "3 days 4 h" / "18 h" between two local ISO times. */
export function durationLabel(from: string, to: string): string {
  const hours = Math.round(
    (Date.parse(`${to.slice(0, 19)}Z`) - Date.parse(`${from.slice(0, 19)}Z`)) / 3.6e6,
  );
  const days = Math.floor(hours / 24);
  return days ? `${days} day${days > 1 ? "s" : ""} ${hours % 24} h` : `${hours} h`;
}

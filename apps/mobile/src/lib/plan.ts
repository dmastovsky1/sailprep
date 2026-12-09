import type { Brief, Plan } from "./types";

export function planOf(brief: Brief): Plan {
  return {
    venue: brief.venue.name,
    lat: brief.venue.latitude,
    lon: brief.venue.longitude,
    boat: brief.boat.key,
    date: brief.date,
    start: brief.start.slice(0, 5),
    end: brief.end.slice(0, 5),
  };
}

export function planKey(plan: Plan): string {
  return [
    plan.lat.toFixed(3),
    plan.lon.toFixed(3),
    plan.boat,
    plan.date,
    plan.start,
    plan.end,
  ].join("|");
}

export function briefPath(plan: Plan): string {
  const params = new URLSearchParams({
    venue: plan.venue,
    lat: String(plan.lat),
    lon: String(plan.lon),
    boat: plan.boat,
    date: plan.date,
    start: plan.start,
    end: plan.end,
  });
  return `/api/v1/brief?${params.toString()}`;
}

/** Briefs for races that are over are dropped from the phone. */
export function isPast(plan: Plan, today: string): boolean {
  return plan.date < today;
}

import { briefPath } from "./plan";
import type { BoatClass, Brief, Plan, Venue } from "./types";

/**
 * The phone can't reach "localhost" on the laptop, so point EXPO_PUBLIC_API_URL at the
 * laptop's LAN address (for example http://192.168.1.20:8000) when running against
 * `docker compose up`.
 */
export const API_URL = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${API_URL}${path}`);
  if (!res.ok) {
    const body = (await res.json().catch(() => ({}))) as { detail?: unknown };
    throw new Error(typeof body.detail === "string" ? body.detail : `HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export const getBoats = () => get<BoatClass[]>("/api/v1/boat-classes");

export const searchVenues = (q: string) =>
  get<Venue[]>(`/api/v1/venues/search?q=${encodeURIComponent(q)}`);

export const getBrief = (plan: Plan) => get<Brief>(briefPath(plan));
